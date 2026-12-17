"""Cross-dataset linkage, image overlap, and domain-shift analysis (Adoption vs Pawpularity)."""

from __future__ import annotations

import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import imagehash
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    PAWPULARITY_DIR,
)
from aifurgood.governance import save_json, sha256_file, utc_now_iso


def _hash_image_worker(args: tuple[str, str, str]) -> dict[str, Any]:
    """Compute SHA-256, 64-bit dhash, width, height, and aspect ratio for one image."""
    split_label, path_str, stem_mode = args
    p = Path(path_str)
    sha = sha256_file(p)
    with Image.open(p) as img:
        w, h = img.size
        dh = int(str(imagehash.dhash(img.convert("RGB"), hash_size=8)), 16)
    return {
        "split": split_label,
        "name": p.name,
        "is_primary": p.stem.endswith("-1") if stem_mode == "adoption" else True,
        "sha256": sha,
        "dhash_u64": dh,
        "width": int(w),
        "height": int(h),
        "aspect_ratio": float(w / h) if h else 0.0,
        "size_bytes": p.stat().st_size,
    }


def _popcount_u64(arr: np.ndarray) -> np.ndarray:
    b = arr.view(np.uint8).reshape(*arr.shape, 8)
    return np.unpackbits(b, axis=-1).sum(axis=-1)


def _match_hashes_lsh(
    paw_hashes: np.ndarray,
    ad_hashes: np.ndarray,
    max_dist: int = 6,
) -> list[tuple[int, int, int]]:
    """Exact pigeonhole 4x16-bit LSH index guaranteeing 100% recall for Hamming <= 6?

    With 4 chunks of 16 bits, pigeonhole guarantees 100% recall up to Hamming <= 3.
    For Hamming <= 6, we use 8 chunks of 8 bits (pigeonhole guarantees 100% recall up to <= 7!).
    """
    # Build 8 hash tables keyed by (byte_idx, byte_val)
    buckets: list[dict[int, list[int]]] = [defaultdict(list) for _ in range(8)]
    for ad_idx, val in enumerate(ad_hashes.tolist()):
        for b in range(8):
            byte_val = (val >> (b * 8)) & 0xFF
            buckets[b][byte_val].append(ad_idx)

    matches: list[tuple[int, int, int]] = []
    for paw_idx, pval in enumerate(paw_hashes.tolist()):
        candidates: set[int] = set()
        for b in range(8):
            byte_val = (pval >> (b * 8)) & 0xFF
            cand_list = buckets[b].get(byte_val)
            if cand_list:
                candidates.update(cand_list)
        if not candidates:
            continue
        cand_arr = np.fromiter(candidates, dtype=np.int64)
        dists = _popcount_u64(np.uint64(pval) ^ ad_hashes[cand_arr])
        hit_mask = dists <= max_dist
        for a_idx, d in zip(cand_arr[hit_mask].tolist(), dists[hit_mask].tolist()):
            matches.append((paw_idx, int(a_idx), int(d)))
    return matches


def _id_format_profile(series: pd.Series) -> dict[str, Any]:
    s = series.astype(str)
    lengths = s.str.len()
    return {
        "count": int(len(s)),
        "min_len": int(lengths.min()),
        "max_len": int(lengths.max()),
        "all_hex32": bool(s.str.fullmatch(r"[0-9a-f]{32}").all()),
        "all_hex9": bool(s.str.fullmatch(r"[0-9a-f]{9}").all()),
        "all_alnum": bool(s.str.fullmatch(r"[A-Za-z0-9]+").all()),
        "regex_pattern_summary": (
            "32-char lowercase hex"
            if bool(s.str.fullmatch(r"[0-9a-f]{32}").all())
            else "9-char lowercase hex"
            if bool(s.str.fullmatch(r"[0-9a-f]{9}").all())
            else "mixed alphanumeric"
        ),
    }


def _ks_and_smd(a: np.ndarray, b: np.ndarray) -> dict[str, float]:
    ks_stat, ks_p = stats.ks_2samp(a, b)
    pooled_std = np.sqrt(0.5 * (np.var(a, ddof=1) + np.var(b, ddof=1)))
    smd = (np.mean(a) - np.mean(b)) / pooled_std if pooled_std > 0 else 0.0
    return {
        "adoption_primary_mean": round(float(np.mean(a)), 4),
        "adoption_primary_median": round(float(np.median(a)), 4),
        "pawpularity_mean": round(float(np.mean(b)), 4),
        "pawpularity_median": round(float(np.median(b)), 4),
        "standardized_mean_diff": round(float(smd), 4),
        "ks_statistic": round(float(ks_stat), 4),
        "ks_p_value": float(ks_p),
    }


def run_eda_cross_dataset(max_workers: int = 6) -> dict[str, Any]:
    """Check identifier linkage, exact/near-duplicate image overlap, and domain shift."""
    ad_train = pd.read_csv(ADOPTION_DIR / "train" / "train.csv")
    ad_test = pd.read_csv(ADOPTION_DIR / "test" / "test.csv")
    paw_train = pd.read_csv(PAWPULARITY_DIR / "train.csv")
    paw_test = pd.read_csv(PAWPULARITY_DIR / "test.csv")

    ad_ids = set(ad_train["PetID"].astype(str)) | set(ad_test["PetID"].astype(str))
    paw_ids = set(paw_train["Id"].astype(str)) | set(paw_test["Id"].astype(str))
    id_overlap_count = len(ad_ids & paw_ids)

    # Hash all Adoption images and all Pawpularity images
    ad_tasks = [
        ("adoption_train", str(p), "adoption")
        for p in sorted((ADOPTION_DIR / "train_images").glob("*.jpg"))
    ] + [
        ("adoption_test", str(p), "adoption")
        for p in sorted((ADOPTION_DIR / "test_images").glob("*.jpg"))
    ]
    paw_tasks = [
        ("pawpularity_train", str(p), "pawpularity")
        for p in sorted((PAWPULARITY_DIR / "train").glob("*.jpg"))
    ] + [
        ("pawpularity_test", str(p), "pawpularity")
        for p in sorted((PAWPULARITY_DIR / "test").glob("*.jpg"))
    ]

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        ad_rows = list(pool.map(_hash_image_worker, ad_tasks, chunksize=256))
        paw_rows = list(pool.map(_hash_image_worker, paw_tasks, chunksize=128))

    ad_df = pd.DataFrame(ad_rows)
    paw_df = pd.DataFrame(paw_rows)

    # Exact SHA-256 overlap
    ad_sha_set = set(ad_df["sha256"])
    paw_sha_set = set(paw_df["sha256"])
    exact_sha_overlap_hashes = ad_sha_set & paw_sha_set
    paw_exact_matched = int(paw_df["sha256"].isin(exact_sha_overlap_hashes).sum())
    ad_exact_matched = int(ad_df["sha256"].isin(exact_sha_overlap_hashes).sum())

    # Exact & near-duplicate dhash matching via 8x8-bit pigeonhole LSH (100% recall for dist <= 6)
    paw_hashes = paw_df["dhash_u64"].to_numpy(dtype=np.uint64)
    ad_hashes = ad_df["dhash_u64"].to_numpy(dtype=np.uint64)
    lsh_matches = _match_hashes_lsh(paw_hashes, ad_hashes, max_dist=6)

    paw_matched_d0 = len({p for p, _, d in lsh_matches if d == 0})
    paw_matched_d4 = len({p for p, _, d in lsh_matches if d <= 4})
    paw_matched_d6 = len({p for p, _, d in lsh_matches if d <= 6})
    ad_matched_d4 = len({a for _, a, d in lsh_matches if d <= 4})
    ad_primary_d4 = len({a for _, a, d in lsh_matches if d <= 4 and bool(ad_df.iloc[a]["is_primary"])})

    # Domain shift between Adoption train primary images (-1.jpg) and Pawpularity train images
    ad_tr_prim = ad_df[(ad_df["split"] == "adoption_train") & (ad_df["is_primary"])]
    paw_tr = paw_df[paw_df["split"] == "pawpularity_train"]

    domain_shift = {
        "width": _ks_and_smd(
            ad_tr_prim["width"].to_numpy(dtype=np.float64),
            paw_tr["width"].to_numpy(dtype=np.float64),
        ),
        "height": _ks_and_smd(
            ad_tr_prim["height"].to_numpy(dtype=np.float64),
            paw_tr["height"].to_numpy(dtype=np.float64),
        ),
        "aspect_ratio": _ks_and_smd(
            ad_tr_prim["aspect_ratio"].to_numpy(dtype=np.float64),
            paw_tr["aspect_ratio"].to_numpy(dtype=np.float64),
        ),
        "file_size_bytes": _ks_and_smd(
            ad_tr_prim["size_bytes"].to_numpy(dtype=np.float64),
            paw_tr["size_bytes"].to_numpy(dtype=np.float64),
        ),
    }

    legitimate_join_exists = bool(id_overlap_count > 0 or paw_exact_matched > 0 or paw_matched_d4 > 0)

    report: dict[str, Any] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "identifier_comparison": {
            "adoption_petid_format": _id_format_profile(
                pd.concat([ad_train["PetID"], ad_test["PetID"]], ignore_index=True)
            ),
            "pawpularity_id_format": _id_format_profile(
                pd.concat([paw_train["Id"], paw_test["Id"]], ignore_index=True)
            ),
            "exact_id_overlap_count": id_overlap_count,
        },
        "image_overlap_comparison": {
            "adoption_total_images_checked": int(len(ad_df)),
            "pawpularity_total_images_checked": int(len(paw_df)),
            "exact_sha256_unique_hash_overlap": len(exact_sha_overlap_hashes),
            "pawpularity_images_with_exact_sha256_match": paw_exact_matched,
            "adoption_images_with_exact_sha256_match": ad_exact_matched,
            "dhash_eq_0_pawpularity_matched_images": paw_matched_d0,
            "dhash_le_4_pawpularity_matched_images": paw_matched_d4,
            "dhash_le_4_adoption_matched_images": ad_matched_d4,
            "dhash_le_4_adoption_primary_matched_images": ad_primary_d4,
            "dhash_le_6_pawpularity_matched_images": paw_matched_d6,
            "lsh_pair_count_le_6": len(lsh_matches),
        },
        "legitimate_record_linkage_exists": legitimate_join_exists,
        "domain_shift_adoption_primary_vs_pawpularity_train": domain_shift,
        "cross_dataset_evaluation_methodology": {
            "summary": (
                "No direct record join is assumed. Predicted Pawpularity p_hat(x) computed on Adoption "
                "photos is strictly a derived synthetic feature / model prediction, NOT observed engagement."
            ),
            "protocol_steps": [
                "Train Pawpularity vision predictor strictly on Pawpularity near-duplicate-grouped CV.",
                "Audit domain shift (resolution, aspect ratio, species mix, covariate distribution) between Pawpularity train and Adoption images.",
                "Score Adoption images locally out-of-sample to produce derived feature p_hat(x) with predictive uncertainty.",
                "Evaluate whether p_hat(x) adds incremental out-of-fold predictive value for AdoptionSpeed beyond tabular covariates under RescuerID-grouped CV.",
                "Control for confounders (Species, Age, Breed, PhotoAmt) before interpreting any association between p_hat(x) and AdoptionSpeed as visual attention disparity.",
            ],
        },
    }

    private = {
        "lsh_match_count_le_6": len(lsh_matches),
        "exact_sha_overlap_count": len(exact_sha_overlap_hashes),
    }
    save_json(ARTIFACTS_PRIVATE_DIR / "cross_dataset_diagnostics.json", private)
    save_json(ARTIFACTS_PUBLIC_DIR / "eda_cross_dataset.json", report)
    return report
