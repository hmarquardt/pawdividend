"""Aggregate exploratory data analysis and near-duplicate-safe CV for PetFinder Pawpularity."""

from __future__ import annotations

import time
import tracemalloc
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import imagehash
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.model_selection import StratifiedGroupKFold

from aifurgood.config import (
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    GLOBAL_SEED,
    PAWPULARITY_DIR,
)
from aifurgood.governance import save_json, sha256_file, utc_now_iso

COMPOSITION_FLAGS = [
    "Subject Focus",
    "Eyes",
    "Face",
    "Near",
    "Action",
    "Accessory",
    "Group",
    "Collage",
    "Human",
    "Occlusion",
    "Info",
    "Blur",
]


def _paw_image_worker(path_str: str) -> dict[str, Any]:
    """Compute dimensions, quality proxies, EXIF presence, SHA-256, dhash, and phash."""
    p = Path(path_str)
    img_id = p.stem
    size_bytes = p.stat().st_size
    sha = sha256_file(p)
    with Image.open(p) as img:
        w, h = img.size
        mode = img.mode
        exif = img.getexif()
        has_exif = bool(exif and len(exif) > 0)
        rgb = img.convert("RGB")
        # 64-bit perceptual hashes
        dh = int(str(imagehash.dhash(rgb, hash_size=8)), 16)
        ph = int(str(imagehash.phash(rgb, hash_size=8)), 16)
        # Lightweight quality metrics on 128x128 thumbnail
        thumb = rgb.resize((128, 128), Image.Resampling.BILINEAR)
        arr = np.asarray(thumb, dtype=np.float32) / 255.0
        hsv_arr = np.asarray(thumb.convert("HSV"), dtype=np.float32) / 255.0

    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    brightness = float(np.mean(lum))
    contrast = float(np.std(lum))
    saturation = float(np.mean(hsv_arr[:, :, 1]))
    # Discrete 2D Laplacian variance as sharpness proxy
    lap = (
        -4.0 * lum[1:-1, 1:-1]
        + lum[:-2, 1:-1]
        + lum[2:, 1:-1]
        + lum[1:-1, :-2]
        + lum[1:-1, 2:]
    )
    sharpness = float(np.var(lap))

    return {
        "id": img_id,
        "size_bytes": size_bytes,
        "sha256": sha,
        "width": int(w),
        "height": int(h),
        "aspect_ratio": float(w / h) if h else 0.0,
        "megapixels": float((w * h) / 1_000_000.0),
        "mode": mode,
        "has_exif": has_exif,
        "dhash_u64": dh,
        "phash_u64": ph,
        "brightness": brightness,
        "contrast": contrast,
        "saturation": saturation,
        "sharpness_lap_var": sharpness,
    }


def _popcount_u64(arr: np.ndarray) -> np.ndarray:
    """Vectorized bit popcount for uint64 NumPy array."""
    b = arr.view(np.uint8).reshape(*arr.shape, 8)
    return np.unpackbits(b, axis=-1).sum(axis=-1)


def _find_near_dup_pairs(
    hashes_u64: np.ndarray, threshold: int = 4, block_size: int = 512
) -> list[tuple[int, int, int]]:
    """Find all (i, j, dist) pairs with i < j and Hamming distance <= threshold."""
    n = len(hashes_u64)
    pairs: list[tuple[int, int, int]] = []
    for i0 in range(0, n, block_size):
        i1 = min(i0 + block_size, n)
        xor_block = hashes_u64[i0:i1, None] ^ hashes_u64[None, :]
        dist = _popcount_u64(xor_block)
        rows, cols = np.where(dist <= threshold)
        for r, c in zip(rows.tolist(), cols.tolist()):
            gi = i0 + r
            if gi < c:
                pairs.append((gi, c, int(dist[r, c])))
    return pairs


def _connected_components(n: int, edges: list[tuple[int, int]]) -> np.ndarray:
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for u, v in edges:
        ru, rv = find(u), find(v)
        if ru != rv:
            parent[rv] = ru

    roots = [find(i) for i in range(n)]
    return np.asarray(roots, dtype=np.int64)


def make_pawpularity_cv_splits(
    df: pd.DataFrame,
    cluster_ids: np.ndarray,
    n_splits: int = 5,
    seed: int = GLOBAL_SEED,
) -> np.ndarray:
    """Create deterministic StratifiedGroupKFold splits grouped by near-duplicate clusters."""
    y_bins = pd.qcut(df["Pawpularity"], q=10, labels=False, duplicates="drop").to_numpy()
    cv = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    folds = np.full(len(df), -1, dtype=np.int64)
    for fold_idx, (_, val_idx) in enumerate(cv.split(df, y_bins, cluster_ids)):
        folds[val_idx] = fold_idx
    return folds


def _quantiles(arr: pd.Series | np.ndarray) -> dict[str, float]:
    s = pd.Series(arr).dropna().astype(float)
    return {
        "count": int(len(s)),
        "mean": round(float(s.mean()), 4),
        "std": round(float(s.std(ddof=1)), 4) if len(s) > 1 else 0.0,
        "min": round(float(s.min()), 4),
        "p01": round(float(np.percentile(s, 1)), 4),
        "p05": round(float(np.percentile(s, 5)), 4),
        "p10": round(float(np.percentile(s, 10)), 4),
        "p25": round(float(np.percentile(s, 25)), 4),
        "median": round(float(np.percentile(s, 50)), 4),
        "p75": round(float(np.percentile(s, 75)), 4),
        "p90": round(float(np.percentile(s, 90)), 4),
        "p95": round(float(np.percentile(s, 95)), 4),
        "p99": round(float(np.percentile(s, 99)), 4),
        "max": round(float(s.max()), 4),
    }


def _benchmark_lightweight_vision(sample_paths: list[str]) -> dict[str, Any]:
    """Measure M2 wall-clock throughput & RAM for PIL decode + 224x224 normalization."""
    tracemalloc.start()
    t0 = time.perf_counter()
    for p in sample_paths:
        with Image.open(p) as img:
            arr = np.asarray(
                img.convert("RGB").resize((224, 224), Image.Resampling.BILINEAR),
                dtype=np.float32,
            )
            _ = float(arr.mean())
    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    n = len(sample_paths)
    return {
        "sample_size": n,
        "wall_seconds": round(elapsed, 4),
        "images_per_second_single_thread": round(n / elapsed, 2) if elapsed > 0 else 0.0,
        "peak_traced_ram_mb": round(peak / (1024**2), 2),
        "estimated_full_9912_train_decode_seconds_single_thread": round(
            9912.0 * elapsed / n, 2
        )
        if n > 0
        else 0.0,
    }


def run_eda_pawpularity(max_workers: int = 6) -> dict[str, Any]:
    """Run aggregate EDA on PetFinder Pawpularity and save public + private artifacts."""
    train_df = pd.read_csv(PAWPULARITY_DIR / "train.csv")
    test_df = pd.read_csv(PAWPULARITY_DIR / "test.csv")

    train_paths = [str(PAWPULARITY_DIR / "train" / f"{i}.jpg") for i in train_df["Id"]]
    test_paths = [str(PAWPULARITY_DIR / "test" / f"{i}.jpg") for i in test_df["Id"]]

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        train_img_stats = list(pool.map(_paw_image_worker, train_paths, chunksize=128))
        test_img_stats = list(pool.map(_paw_image_worker, test_paths, chunksize=8))

    img_df = pd.DataFrame(train_img_stats)
    merged = train_df.merge(img_df, left_on="Id", right_on="id", how="inner")

    # Target distribution
    y = merged["Pawpularity"].to_numpy(dtype=np.float64)
    hist_counts, hist_edges = np.histogram(y, bins=np.linspace(0, 100, 21))
    hist_bins = [
        {
            "bin_left": float(hist_edges[i]),
            "bin_right": float(hist_edges[i + 1]),
            "count": int(hist_counts[i]),
            "pct": round(100.0 * int(hist_counts[i]) / len(y), 3),
        }
        for i in range(len(hist_counts))
    ]

    target_summary = {
        "quantiles": _quantiles(y),
        "skewness": round(float(stats.skew(y)), 4),
        "excess_kurtosis": round(float(stats.kurtosis(y)), 4),
        "boundary_spikes": {
            "eq_100_count": int((y == 100).sum()),
            "eq_100_pct": round(100.0 * float((y == 100).mean()), 3),
            "le_5_count": int((y <= 5).sum()),
            "le_5_pct": round(100.0 * float((y <= 5).mean()), 3),
            "eq_1_count": int((y == 1).sum()),
            "eq_1_pct": round(100.0 * float((y == 1).mean()), 3),
        },
        "histogram_20_bins": hist_bins,
    }

    # Composition flags
    flag_stats = []
    for col in COMPOSITION_FLAGS:
        tr_pos = merged[col] == 1
        y1 = y[tr_pos]
        y0 = y[~tr_pos]
        r_pearson, p_pearson = stats.pearsonr(merged[col], y)
        rho_spearman, p_spearman = stats.spearmanr(merged[col], y)
        _, p_mwu = stats.mannwhitneyu(y1, y0, alternative="two-sided")
        flag_stats.append(
            {
                "flag": col,
                "train_prevalence_pct": round(100.0 * float(tr_pos.mean()), 3),
                "test_prevalence_pct": round(100.0 * float((test_df[col] == 1).mean()), 3),
                "mean_pawpularity_when_1": round(float(y1.mean()), 4),
                "mean_pawpularity_when_0": round(float(y0.mean()), 4),
                "mean_diff": round(float(y1.mean() - y0.mean()), 4),
                "pearson_r": round(float(r_pearson), 4),
                "pearson_p": float(p_pearson),
                "spearman_rho": round(float(rho_spearman), 4),
                "spearman_p": float(p_spearman),
                "mann_whitney_p": float(p_mwu),
            }
        )

    # Image dimensions & quality correlations
    orientations = np.where(
        merged["width"] > merged["height"],
        "landscape",
        np.where(merged["width"] < merged["height"], "portrait", "square"),
    )
    orient_counts = Counter(orientations.tolist())
    image_quality_summary = {
        "width_quantiles": _quantiles(merged["width"]),
        "height_quantiles": _quantiles(merged["height"]),
        "aspect_ratio_quantiles": _quantiles(merged["aspect_ratio"]),
        "megapixels_quantiles": _quantiles(merged["megapixels"]),
        "file_size_bytes_quantiles": _quantiles(merged["size_bytes"]),
        "orientation_counts": dict(sorted(orient_counts.items())),
        "has_exif_pct": round(100.0 * float(merged["has_exif"].mean()), 3),
        "pixel_quality_quantiles": {
            "brightness": _quantiles(merged["brightness"]),
            "contrast": _quantiles(merged["contrast"]),
            "saturation": _quantiles(merged["saturation"]),
            "sharpness_lap_var": _quantiles(merged["sharpness_lap_var"]),
        },
        "spearman_with_pawpularity": {},
    }
    for feat in [
        "width",
        "height",
        "aspect_ratio",
        "megapixels",
        "size_bytes",
        "brightness",
        "contrast",
        "saturation",
        "sharpness_lap_var",
    ]:
        rho, pval = stats.spearmanr(merged[feat], y)
        image_quality_summary["spearman_with_pawpularity"][feat] = {
            "spearman_rho": round(float(rho), 4),
            "p_value": float(pval),
        }

    # Exact and near-duplicate detection via SHA-256 and dhash/phash
    sha_series = merged["sha256"]
    sha_vc = sha_series.value_counts()
    dhash_arr = merged["dhash_u64"].to_numpy(dtype=np.uint64)
    phash_arr = merged["phash_u64"].to_numpy(dtype=np.uint64)

    dhash_pairs_4 = _find_near_dup_pairs(dhash_arr, threshold=4)
    dhash_pairs_6 = _find_near_dup_pairs(dhash_arr, threshold=6)
    phash_pairs_4 = _find_near_dup_pairs(phash_arr, threshold=4)

    # Combined near-duplicate clusters (dhash <= 4 OR phash <= 4)
    combined_edges = [(i, j) for i, j, _ in dhash_pairs_4] + [
        (i, j) for i, j, _ in phash_pairs_4
    ]
    cluster_ids = _connected_components(len(merged), combined_edges)
    cluster_vc = pd.Series(cluster_ids).value_counts()
    multi_clusters = cluster_vc[cluster_vc > 1]

    # Target label spread inside near-duplicate pairs
    pair_diffs_d4 = [abs(float(y[i] - y[j])) for i, j, _ in dhash_pairs_4]
    pair_diffs_p4 = [abs(float(y[i] - y[j])) for i, j, _ in phash_pairs_4]

    # Train vs test overlap
    te_sha = {r["sha256"] for r in test_img_stats}
    tr_sha = set(sha_series.tolist())
    te_dhash = np.asarray([r["dhash_u64"] for r in test_img_stats], dtype=np.uint64)
    tr_te_dhash_dist = _popcount_u64(dhash_arr[:, None] ^ te_dhash[None, :])
    tr_te_near_dups_4 = int((tr_te_dhash_dist <= 4).any(axis=1).sum())

    dup_summary = {
        "exact_sha256_duplicate_groups_in_train": int((sha_vc > 1).sum()),
        "exact_sha256_excess_files_in_train": int((sha_vc[sha_vc > 1] - 1).sum()),
        "dhash_le_4_pair_count": len(dhash_pairs_4),
        "dhash_le_6_pair_count": len(dhash_pairs_6),
        "phash_le_4_pair_count": len(phash_pairs_4),
        "combined_near_dup_cluster_count_size_ge_2": int(len(multi_clusters)),
        "images_in_near_dup_clusters": int(multi_clusters.sum()),
        "max_cluster_size": int(cluster_vc.max()),
        "dhash_le_4_abs_score_diff_quantiles": _quantiles(pair_diffs_d4)
        if pair_diffs_d4
        else {},
        "phash_le_4_abs_score_diff_quantiles": _quantiles(pair_diffs_p4)
        if pair_diffs_p4
        else {},
        "train_vs_test_exact_sha256_overlap": len(tr_sha & te_sha),
        "train_vs_test_dhash_le_4_matches": tr_te_near_dups_4,
    }

    # Grouped CV + tabular composition baseline RMSE vs constant-mean baseline
    folds = make_pawpularity_cv_splits(merged, cluster_ids, n_splits=5, seed=GLOBAL_SEED)
    X_flags = merged[COMPOSITION_FLAGS].to_numpy(dtype=np.float64)
    oof_mean = np.zeros(len(merged), dtype=np.float64)
    oof_ridge = np.zeros(len(merged), dtype=np.float64)
    fold_stats = []
    fold_cluster_sets = []
    for f_idx in range(5):
        val_mask = folds == f_idx
        tr_mask = ~val_mask
        fold_cluster_sets.append(set(cluster_ids[val_mask].tolist()))

        const_pred = float(y[tr_mask].mean())
        oof_mean[val_mask] = const_pred

        model = Ridge(alpha=10.0)
        model.fit(X_flags[tr_mask], y[tr_mask])
        oof_ridge[val_mask] = model.predict(X_flags[val_mask])

        fold_stats.append(
            {
                "fold": f_idx,
                "row_count": int(val_mask.sum()),
                "unique_clusters": len(fold_cluster_sets[-1]),
                "target_mean": round(float(y[val_mask].mean()), 4),
                "target_std": round(float(y[val_mask].std(ddof=1)), 4),
            }
        )

    max_cluster_overlap = max(
        len(fold_cluster_sets[i] & fold_cluster_sets[j])
        for i in range(5)
        for j in range(i + 1, 5)
    )
    baseline_rmse = float(np.sqrt(mean_squared_error(y, oof_mean)))
    flags_ridge_rmse = float(np.sqrt(mean_squared_error(y, oof_ridge)))
    flags_ridge_r2 = float(r2_score(y, oof_ridge))

    vision_bench = _benchmark_lightweight_vision(train_paths[:500])

    report: dict[str, Any] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "train_row_count": int(len(merged)),
        "test_row_count": int(len(test_df)),
        "target_distribution": target_summary,
        "composition_flags_analysis": flag_stats,
        "tabular_flags_cv_signal": {
            "cv_method": "StratifiedGroupKFold(n_splits=5, group='near_dup_cluster', stratify='Pawpularity_decile')",
            "seed": GLOBAL_SEED,
            "max_cluster_overlap_across_folds": max_cluster_overlap,
            "constant_mean_oof_rmse": round(baseline_rmse, 4),
            "ridge_12_flags_oof_rmse": round(flags_ridge_rmse, 4),
            "ridge_12_flags_oof_r2": round(flags_ridge_r2, 6),
            "rmse_improvement_over_mean": round(baseline_rmse - flags_ridge_rmse, 4),
            "folds": fold_stats,
        },
        "image_dimensions_and_quality": image_quality_summary,
        "duplicate_and_leakage_analysis": dup_summary,
        "lightweight_vision_benchmark": vision_bench,
    }

    # Private diagnostics (cluster member counts / anonymized index pairs only)
    private = {
        "dhash_le_4_pair_count": len(dhash_pairs_4),
        "phash_le_4_pair_count": len(phash_pairs_4),
        "multi_cluster_sizes": sorted([int(x) for x in multi_clusters.tolist()], reverse=True),
    }
    save_json(ARTIFACTS_PRIVATE_DIR / "pawpularity_diagnostics.json", private)
    save_json(ARTIFACTS_PUBLIC_DIR / "eda_pawpularity.json", report)
    return report
