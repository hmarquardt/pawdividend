"""Immutable Phase 0B split manifest builders with strict group and duplicate isolation."""

from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import imagehash
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    EXTERNAL_DATA_DIR,
    GLOBAL_SEED,
    PAWPULARITY_DIR,
)
from aifurgood.governance import save_json, sha256_file, utc_now_iso

SPLITS_DIR = ARTIFACTS_PRIVATE_DIR / "splits"


def _hash_img_sha_dhash_phash(args: tuple[str, bool]) -> dict[str, Any]:
    path_str, compute_phash = args
    p = Path(path_str)
    sha = sha256_file(p)
    with Image.open(p) as img:
        rgb = img.convert("RGB")
        dh = int(str(imagehash.dhash(rgb, hash_size=8)), 16)
        ph = int(str(imagehash.phash(rgb, hash_size=8)), 16) if compute_phash else 0
    return {"name": p.name, "stem": p.stem, "sha256": sha, "dhash_u64": dh, "phash_u64": ph}


def _popcount_u64(arr: np.ndarray) -> np.ndarray:
    b = arr.view(np.uint8).reshape(*arr.shape, 8)
    return np.unpackbits(b, axis=-1).sum(axis=-1)


def _find_pairs_within(hashes_u64: np.ndarray, threshold: int = 6, block_size: int = 512) -> list[tuple[int, int]]:
    n = len(hashes_u64)
    edges: list[tuple[int, int]] = []
    for i0 in range(0, n, block_size):
        i1 = min(i0 + block_size, n)
        dist = _popcount_u64(hashes_u64[i0:i1, None] ^ hashes_u64[None, :])
        rows, cols = np.where(dist <= threshold)
        for r, c in zip(rows.tolist(), cols.tolist()):
            gi = i0 + r
            if gi < c:
                edges.append((gi, c))
    return edges


def _find_cross_matches_lsh(
    paw_hashes: np.ndarray, ad_hashes: np.ndarray, max_dist: int = 6
) -> set[int]:
    """Return indices in paw_hashes that match any hash in ad_hashes within Hamming <= max_dist."""
    buckets: list[dict[int, list[int]]] = [defaultdict(list) for _ in range(8)]
    for idx, val in enumerate(ad_hashes.tolist()):
        for b in range(8):
            buckets[b][(val >> (b * 8)) & 0xFF].append(idx)

    matched_paw: set[int] = set()
    for p_idx, pval in enumerate(paw_hashes.tolist()):
        cands: set[int] = set()
        for b in range(8):
            lst = buckets[b].get((pval >> (b * 8)) & 0xFF)
            if lst:
                cands.update(lst)
        if not cands:
            continue
        carr = np.fromiter(cands, dtype=np.int64)
        dists = _popcount_u64(np.uint64(pval) ^ ad_hashes[carr])
        if np.any(dists <= max_dist):
            matched_paw.add(p_idx)
    return matched_paw


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra

    def labels(self) -> np.ndarray:
        roots = [self.find(i) for i in range(len(self.parent))]
        uniq = {r: idx for idx, r in enumerate(sorted(set(roots)))}
        return np.asarray([uniq[r] for r in roots], dtype=np.int64)


def _stratified_group_dev_holdout(
    y: np.ndarray, groups: np.ndarray, seed: int = GLOBAL_SEED
) -> tuple[np.ndarray, np.ndarray]:
    """Freeze 20% untouched holdout + 5-fold dev split using StratifiedGroupKFold."""
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    holdout_mask = np.zeros(len(y), dtype=bool)
    for fold_idx, (_, val_idx) in enumerate(outer.split(np.zeros(len(y)), y, groups)):
        if fold_idx == 0:
            holdout_mask[val_idx] = True
            break

    folds = np.full(len(y), -1, dtype=np.int64)
    dev_idx = np.where(~holdout_mask)[0]
    inner = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed + 1)
    for f_idx, (_, val_rel) in enumerate(
        inner.split(np.zeros(len(dev_idx)), y[dev_idx], groups[dev_idx])
    ):
        folds[dev_idx[val_rel]] = f_idx

    # Verify zero group overlap across dev/holdout and across dev folds
    hold_groups = set(groups[holdout_mask].tolist())
    dev_groups = set(groups[~holdout_mask].tolist())
    assert len(hold_groups & dev_groups) == 0, "Group overlap between dev and holdout!"
    for i in range(5):
        gi = set(groups[folds == i].tolist())
        assert len(gi & hold_groups) == 0
        for j in range(i + 1, 5):
            gj = set(groups[folds == j].tolist())
            assert len(gi & gj) == 0
    return holdout_mask, folds


def build_adoption_splits(max_workers: int = 6) -> dict[str, Any]:
    """Build RescuerID + exact-image connected-component split manifest for Adoption train."""
    df = pd.read_csv(ADOPTION_DIR / "train" / "train.csv", usecols=["PetID", "RescuerID", "AdoptionSpeed"])
    n = len(df)
    pet_to_row = {str(pid): idx for idx, pid in enumerate(df["PetID"])}

    img_paths = sorted(str(p) for p in (ADOPTION_DIR / "train_images").glob("*.jpg"))
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        img_info = list(
            pool.map(_hash_img_sha_dhash_phash, [(p, False) for p in img_paths], chunksize=256)
        )

    by_rescuer: dict[str, list[int]] = defaultdict(list)
    for idx, rid in enumerate(df["RescuerID"].astype(str)):
        by_rescuer[rid].append(idx)

    by_sha: dict[str, list[int]] = defaultdict(list)
    row_shas: dict[int, set[str]] = defaultdict(set)
    for item in img_info:
        pid = item["stem"].rsplit("-", 1)[0]
        r_idx = pet_to_row.get(pid)
        if r_idx is not None:
            by_sha[item["sha256"]].append(r_idx)
            row_shas[r_idx].add(item["sha256"])

    # Audit image hashes shared across multiple distinct rescuers
    shared_sha_rescuer_counts = []
    for sha, rows in by_sha.items():
        distinct_r = df.iloc[rows]["RescuerID"].nunique()
        if distinct_r > 1:
            shared_sha_rescuer_counts.append(int(distinct_r))
    max_rescuers_single_sha = max(shared_sha_rescuer_counts) if shared_sha_rescuer_counts else 0

    uf = _UnionFind(n)
    for rows in by_rescuer.values():
        r0 = rows[0]
        for r in rows[1:]:
            uf.union(r0, r)
    # Connect listings sharing an exact image SHA-256 unless generic (>20 distinct rescuers)
    skipped_generic_hashes = 0
    for sha, rows in by_sha.items():
        distinct_r = df.iloc[rows]["RescuerID"].nunique()
        if distinct_r > 20:
            skipped_generic_hashes += 1
            continue
        r0 = rows[0]
        for r in rows[1:]:
            uf.union(r0, r)

    group_ids = uf.labels()
    group_sizes = pd.Series(group_ids).value_counts()
    max_comp_size = int(group_sizes.max())

    y = df["AdoptionSpeed"].to_numpy(dtype=np.int64)
    holdout_mask, folds = _stratified_group_dev_holdout(y, group_ids, seed=GLOBAL_SEED)

    # Assert zero RescuerID overlap and zero exact image SHA-256 overlap
    def _check_zero_overlap(mask_a: np.ndarray, mask_b: np.ndarray) -> None:
        ra = set(df.loc[mask_a, "RescuerID"].astype(str))
        rb = set(df.loc[mask_b, "RescuerID"].astype(str))
        assert len(ra & rb) == 0, "RescuerID overlap detected!"
        if skipped_generic_hashes == 0:
            sa = {s for idx in np.where(mask_a)[0] for s in row_shas.get(int(idx), ())}
            sb = {s for idx in np.where(mask_b)[0] for s in row_shas.get(int(idx), ())}
            assert len(sa & sb) == 0, "Exact image SHA-256 overlap detected!"

    _check_zero_overlap(~holdout_mask, holdout_mask)
    for i in range(5):
        for j in range(i + 1, 5):
            _check_zero_overlap(folds == i, folds == j)

    manifest_df = pd.DataFrame(
        {
            "PetID": df["PetID"].astype(str),
            "RescuerID": df["RescuerID"].astype(str),
            "AdoptionSpeed": y,
            "adoption_group_id": group_ids,
            "is_holdout": holdout_mask,
            "fold": folds,
        }
    )
    out_path = SPLITS_DIR / "adoption_splits.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_df.to_parquet(out_path, index=False)

    dev_df = manifest_df[~manifest_df["is_holdout"]]
    hold_df = manifest_df[manifest_df["is_holdout"]]
    return {
        "manifest_path": str(out_path.relative_to(ARTIFACTS_PRIVATE_DIR.parent.parent)),
        "manifest_sha256": sha256_file(out_path),
        "total_rows": n,
        "dev_rows": int(len(dev_df)),
        "holdout_rows": int(len(hold_df)),
        "unique_rescuers_total": int(df["RescuerID"].nunique()),
        "unique_connected_components": int(len(group_sizes)),
        "max_component_size": max_comp_size,
        "shared_image_hashes_across_multiple_rescuers": len(shared_sha_rescuer_counts),
        "max_distinct_rescuers_on_single_image": max_rescuers_single_sha,
        "skipped_generic_hashes_gt20_rescuers": skipped_generic_hashes,
        "zero_rescuer_overlap_verified": True,
        "zero_exact_image_overlap_verified": skipped_generic_hashes == 0,
        "holdout_class_pct": {
            str(k): round(100.0 * float((hold_df["AdoptionSpeed"] == k).mean()), 3)
            for k in range(5)
        },
        "dev_class_pct": {
            str(k): round(100.0 * float((dev_df["AdoptionSpeed"] == k).mean()), 3)
            for k in range(5)
        },
        "dev_fold_row_counts": {str(f): int((folds == f).sum()) for f in range(5)},
    }


def build_pawpularity_splits(max_workers: int = 6) -> dict[str, Any]:
    """Build standard and transfer-safe split manifests for Pawpularity train."""
    df = pd.read_csv(PAWPULARITY_DIR / "train.csv", usecols=["Id", "Pawpularity"])
    n = len(df)
    paw_paths = [str(PAWPULARITY_DIR / "train" / f"{pid}.jpg") for pid in df["Id"]]

    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        paw_info = list(
            pool.map(_hash_img_sha_dhash_phash, [(p, True) for p in paw_paths], chunksize=128)
        )

    paw_sha = [x["sha256"] for x in paw_info]
    paw_dhash = np.asarray([x["dhash_u64"] for x in paw_info], dtype=np.uint64)
    paw_phash = np.asarray([x["phash_u64"] for x in paw_info], dtype=np.uint64)

    # Within-Pawpularity near-duplicate connected components (dhash <= 6 OR phash <= 6 OR exact SHA)
    uf = _UnionFind(n)
    for i, j in _find_pairs_within(paw_dhash, threshold=6):
        uf.union(i, j)
    for i, j in _find_pairs_within(paw_phash, threshold=6):
        uf.union(i, j)
    sha_map: dict[str, list[int]] = defaultdict(list)
    for idx, s in enumerate(paw_sha):
        sha_map[s].append(idx)
    for idxs in sha_map.values():
        for idx in idxs[1:]:
            uf.union(idxs[0], idx)

    cluster_ids = uf.labels()
    cluster_vc = pd.Series(cluster_ids).value_counts()

    # Cross-dataset overlap against ALL Adoption images (train + test)
    ad_paths = sorted(
        [str(p) for p in (ADOPTION_DIR / "train_images").glob("*.jpg")]
        + [str(p) for p in (ADOPTION_DIR / "test_images").glob("*.jpg")]
    )
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        ad_info = list(
            pool.map(_hash_img_sha_dhash_phash, [(p, False) for p in ad_paths], chunksize=256)
        )
    ad_sha_set = {x["sha256"] for x in ad_info}
    ad_dhash = np.asarray([x["dhash_u64"] for x in ad_info], dtype=np.uint64)

    direct_overlap_idx = _find_cross_matches_lsh(paw_dhash, ad_dhash, max_dist=6)
    for idx, s in enumerate(paw_sha):
        if s in ad_sha_set:
            direct_overlap_idx.add(idx)

    overlap_clusters = {int(cluster_ids[i]) for i in direct_overlap_idx}
    transfer_excluded = np.asarray([int(c) in overlap_clusters for c in cluster_ids], dtype=bool)

    y_deciles = pd.qcut(df["Pawpularity"], q=10, labels=False, duplicates="drop").to_numpy(dtype=np.int64)
    std_holdout, std_folds = _stratified_group_dev_holdout(y_deciles, cluster_ids, seed=GLOBAL_SEED)

    # Transfer-safe split strictly over non-excluded images
    keep_idx = np.where(~transfer_excluded)[0]
    tr_holdout = np.zeros(n, dtype=bool)
    tr_folds = np.full(n, -1, dtype=np.int64)
    t_hold_sub, t_fold_sub = _stratified_group_dev_holdout(
        y_deciles[keep_idx], cluster_ids[keep_idx], seed=GLOBAL_SEED + 10
    )
    tr_holdout[keep_idx] = t_hold_sub
    tr_folds[keep_idx] = t_fold_sub

    assert not np.any(transfer_excluded & (tr_folds >= 0))
    assert not np.any(transfer_excluded & tr_holdout)

    manifest_df = pd.DataFrame(
        {
            "Id": df["Id"].astype(str),
            "Pawpularity": df["Pawpularity"].to_numpy(dtype=np.int64),
            "paw_cluster_id": cluster_ids,
            "direct_cross_dataset_match": np.isin(np.arange(n), list(direct_overlap_idx)),
            "transfer_excluded": transfer_excluded,
            "std_is_holdout": std_holdout,
            "std_fold": std_folds,
            "transfer_is_holdout": tr_holdout,
            "transfer_fold": tr_folds,
        }
    )
    out_path = SPLITS_DIR / "pawpularity_splits.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_df.to_parquet(out_path, index=False)

    return {
        "manifest_path": str(out_path.relative_to(ARTIFACTS_PRIVATE_DIR.parent.parent)),
        "manifest_sha256": sha256_file(out_path),
        "total_rows": n,
        "unique_near_dup_clusters_dhash_phash_le6": int(len(cluster_vc)),
        "multi_image_clusters": int((cluster_vc > 1).sum()),
        "max_cluster_size": int(cluster_vc.max()),
        "standard_split": {
            "dev_rows": int((~std_holdout).sum()),
            "holdout_rows": int(std_holdout.sum()),
            "dev_mean_target": round(float(df.loc[~std_holdout, "Pawpularity"].mean()), 4),
            "holdout_mean_target": round(float(df.loc[std_holdout, "Pawpularity"].mean()), 4),
            "dev_fold_row_counts": {str(f): int((std_folds == f).sum()) for f in range(5)},
        },
        "transfer_safe_split": {
            "direct_cross_dataset_matches_dhash_le6_or_sha": len(direct_overlap_idx),
            "excluded_rows_with_cluster_expansion": int(transfer_excluded.sum()),
            "excluded_pct": round(100.0 * float(transfer_excluded.mean()), 3),
            "retained_rows": int((~transfer_excluded).sum()),
            "retained_dev_rows": int((tr_folds >= 0).sum()),
            "retained_holdout_rows": int(tr_holdout.sum()),
            "retained_dev_mean_target": round(float(df.loc[tr_folds >= 0, "Pawpularity"].mean()), 4),
            "retained_holdout_mean_target": round(float(df.loc[tr_holdout, "Pawpularity"].mean()), 4),
        },
    }


def build_karlan_splits() -> dict[str, Any]:
    """Build deterministic stratified 80/20 holdout + 5-fold dev split for Karlan & List (2007)."""
    path = EXTERNAL_DATA_DIR / "karlan_list_2007" / "AER merged.dta"
    df = pd.read_stata(path, convert_categoricals=False)
    n = len(df)
    strat_key = (
        df["treatment"].astype(int).astype(str)
        + "_"
        + df["ratio2"].astype(int).astype(str)
        + "_"
        + df["ratio3"].astype(int).astype(str)
        + "_"
        + df["gave"].astype(int).astype(str)
    )

    outer = StratifiedKFold(n_splits=5, shuffle=True, random_state=GLOBAL_SEED)
    holdout_mask = np.zeros(n, dtype=bool)
    for fold_idx, (_, val_idx) in enumerate(outer.split(np.zeros(n), strat_key)):
        if fold_idx == 0:
            holdout_mask[val_idx] = True
            break

    folds = np.full(n, -1, dtype=np.int64)
    dev_idx = np.where(~holdout_mask)[0]
    inner = StratifiedKFold(n_splits=5, shuffle=True, random_state=GLOBAL_SEED + 1)
    for f_idx, (_, val_rel) in enumerate(
        inner.split(np.zeros(len(dev_idx)), strat_key.iloc[dev_idx])
    ):
        folds[dev_idx[val_rel]] = f_idx

    manifest_df = pd.DataFrame(
        {
            "row_idx": np.arange(n, dtype=np.int64),
            "treatment": df["treatment"].to_numpy(dtype=np.int64),
            "ratio2": df["ratio2"].to_numpy(dtype=np.int64),
            "ratio3": df["ratio3"].to_numpy(dtype=np.int64),
            "gave": df["gave"].to_numpy(dtype=np.int64),
            "is_holdout": holdout_mask,
            "fold": folds,
        }
    )
    out_path = SPLITS_DIR / "karlan_splits.parquet"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_df.to_parquet(out_path, index=False)

    dev_df = df.loc[~holdout_mask]
    hold_df = df.loc[holdout_mask]
    return {
        "manifest_path": str(out_path.relative_to(ARTIFACTS_PRIVATE_DIR.parent.parent)),
        "manifest_sha256": sha256_file(out_path),
        "total_rows": n,
        "dev_rows": int(len(dev_df)),
        "holdout_rows": int(len(hold_df)),
        "dev_treatment_pct": round(100.0 * float(dev_df["treatment"].mean()), 3),
        "holdout_treatment_pct": round(100.0 * float(hold_df["treatment"].mean()), 3),
        "dev_response_rate_pct": round(100.0 * float(dev_df["gave"].mean()), 4),
        "holdout_response_rate_pct": round(100.0 * float(hold_df["gave"].mean()), 4),
        "dev_fold_row_counts": {str(f): int((folds == f).sum()) for f in range(5)},
    }


def run_build_split_manifests(max_workers: int = 6) -> dict[str, Any]:
    """Create all immutable Phase 0B split manifests and save aggregate summary."""
    summary = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "seed": GLOBAL_SEED,
        "adoption": build_adoption_splits(max_workers=max_workers),
        "pawpularity": build_pawpularity_splits(max_workers=max_workers),
        "karlan_list_2007": build_karlan_splits(),
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "split_manifest_summary.json", summary)
    return summary
