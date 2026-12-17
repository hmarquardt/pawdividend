"""Frozen vision embedding extraction (MobileNetV3-Large and ConvNeXt-Tiny) on Apple Silicon."""

from __future__ import annotations

import gc
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import imagehash
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import models

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    PAWPULARITY_DIR,
)
from aifurgood.governance import get_process_peak_rss_mb, save_json, sha256_file, utc_now_iso

EMB_DIR = ARTIFACTS_PRIVATE_DIR / "embeddings"


class _ImageListDataset(Dataset):
    def __init__(self, paths: list[Path], transform: Any, max_side: int | None = None) -> None:
        self.paths = paths
        self.transform = transform
        self.max_side = max_side

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, idx: int) -> torch.Tensor:
        with Image.open(self.paths[idx]) as img:
            rgb = img.convert("RGB")
            if self.max_side is not None and max(rgb.size) > self.max_side:
                rgb.thumbnail((self.max_side, self.max_side), Image.Resampling.BILINEAR)
            return self.transform(rgb)


def _extract_backbone(
    model: nn.Module,
    transform: Any,
    paths: list[Path],
    device: torch.device,
    batch_size: int = 64,
    max_side: int | None = None,
) -> tuple[np.ndarray, float]:
    ds = _ImageListDataset(paths, transform=transform, max_side=max_side)
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False, num_workers=0)
    chunks: list[np.ndarray] = []
    t0 = time.perf_counter()
    model.eval()
    with torch.no_grad():
        for xb in loader:
            xb = xb.to(device)
            feats = model(xb)
            chunks.append(feats.detach().cpu().numpy().astype(np.float32))
    if device.type == "mps":
        torch.mps.synchronize()
    elapsed = time.perf_counter() - t0
    return np.concatenate(chunks, axis=0), elapsed


def _hash_worker(path_str: str) -> tuple[str, str, int]:
    p = Path(path_str)
    sha = sha256_file(p)
    with Image.open(p) as img:
        dh = int(str(imagehash.dhash(img.convert("RGB"), hash_size=8)), 16)
    return path_str, sha, dh


def _popcount_u64(arr: np.ndarray) -> np.ndarray:
    b = arr.view(np.uint8).reshape(*arr.shape, 8)
    return np.unpackbits(b, axis=-1).sum(axis=-1)


def _find_candidate_matched_adoption_paths(
    paw_paths: list[Path], max_dist: int = 6
) -> list[Path]:
    """Locate all Adoption train/test images matching any Pawpularity image within dhash<=6 or SHA."""
    ad_all_paths = sorted(
        [str(p) for p in (ADOPTION_DIR / "train_images").glob("*.jpg")]
        + [str(p) for p in (ADOPTION_DIR / "test_images").glob("*.jpg")]
    )
    with ProcessPoolExecutor(max_workers=6) as pool:
        paw_info = list(pool.map(_hash_worker, [str(p) for p in paw_paths], chunksize=128))
        ad_info = list(pool.map(_hash_worker, ad_all_paths, chunksize=256))

    paw_shas = {s for _, s, _ in paw_info}
    paw_dhashes = np.asarray([d for _, _, d in paw_info], dtype=np.uint64)

    buckets: list[dict[int, list[int]]] = [defaultdict(list) for _ in range(8)]
    for idx, val in enumerate(paw_dhashes.tolist()):
        for b in range(8):
            buckets[b][(val >> (b * 8)) & 0xFF].append(idx)

    matched: list[Path] = []
    for p_str, sha, dh in ad_info:
        if sha in paw_shas:
            matched.append(Path(p_str))
            continue
        cands: set[int] = set()
        for b in range(8):
            lst = buckets[b].get((dh >> (b * 8)) & 0xFF)
            if lst:
                cands.update(lst)
        if cands:
            carr = np.fromiter(cands, dtype=np.int64)
            dists = _popcount_u64(np.uint64(dh) ^ paw_dhashes[carr])
            if np.any(dists <= max_dist):
                matched.append(Path(p_str))
    return sorted(set(matched))


def run_extract_embeddings(batch_size: int = 64) -> dict[str, Any]:
    """Extract and cache MobileNetV3-Large and ConvNeXt-Tiny embeddings locally."""
    EMB_DIR.mkdir(parents=True, exist_ok=True)
    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

    paw_df = pd.read_csv(PAWPULARITY_DIR / "train.csv", usecols=["Id"])
    paw_ids = paw_df["Id"].astype(str).tolist()
    paw_paths = [PAWPULARITY_DIR / "train" / f"{pid}.jpg" for pid in paw_ids]

    ad_df = pd.read_csv(ADOPTION_DIR / "train" / "train.csv", usecols=["PetID"])
    ad_prim_pairs = [
        (str(pid), ADOPTION_DIR / "train_images" / f"{pid}-1.jpg")
        for pid in ad_df["PetID"]
        if (ADOPTION_DIR / "train_images" / f"{pid}-1.jpg").exists()
    ]
    ad_prim_ids = [pid for pid, _ in ad_prim_pairs]
    ad_prim_paths = [p for _, p in ad_prim_pairs]

    # Candidate matched Adoption images (including non-primary & test) for Workstream 4 cosine check
    cand_ad_paths = _find_candidate_matched_adoption_paths(paw_paths, max_dist=6)
    cand_ad_rel = [str(p.relative_to(ADOPTION_DIR)) for p in cand_ad_paths]

    save_json(
        EMB_DIR / "embedding_index.json",
        {
            "paw_train_ids": paw_ids,
            "ad_train_primary_pet_ids": ad_prim_ids,
            "cand_ad_rel_paths": cand_ad_rel,
        },
    )

    stats: dict[str, Any] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "derived",
        "device": str(device),
        "batch_size": batch_size,
        "models": {},
    }

    # 1. MobileNetV3-Large (IMAGENET1K_V2, 960-d penultimate)
    mnv3_weights = models.MobileNet_V3_Large_Weights.IMAGENET1K_V2
    mnv3 = models.mobilenet_v3_large(weights=mnv3_weights)
    mnv3.classifier = nn.Identity()
    mnv3 = mnv3.to(device)
    mnv3_tf = mnv3_weights.transforms()

    paw_mnv3, t_paw_mnv3 = _extract_backbone(mnv3, mnv3_tf, paw_paths, device, batch_size=batch_size)
    np.save(EMB_DIR / "paw_train_mnv3.npy", paw_mnv3)

    ad_mnv3, t_ad_mnv3 = _extract_backbone(mnv3, mnv3_tf, ad_prim_paths, device, batch_size=batch_size)
    np.save(EMB_DIR / "ad_train_primary_mnv3.npy", ad_mnv3)

    cand_mnv3, t_cand_mnv3 = _extract_backbone(mnv3, mnv3_tf, cand_ad_paths, device, batch_size=batch_size)
    np.save(EMB_DIR / "cand_ad_matched_mnv3.npy", cand_mnv3)

    stats["models"]["mobilenet_v3_large"] = {
        "weights": "IMAGENET1K_V2 (torchvision BSD-3-Clause)",
        "embedding_dim": int(paw_mnv3.shape[1]),
        "paw_train_shape": list(paw_mnv3.shape),
        "paw_train_seconds": round(t_paw_mnv3, 2),
        "paw_train_img_per_sec": round(len(paw_paths) / t_paw_mnv3, 1),
        "ad_train_primary_shape": list(ad_mnv3.shape),
        "ad_train_primary_seconds": round(t_ad_mnv3, 2),
        "ad_train_primary_img_per_sec": round(len(ad_prim_paths) / t_ad_mnv3, 1),
        "cand_matched_shape": list(cand_mnv3.shape),
        "cand_matched_seconds": round(t_cand_mnv3, 2),
    }

    del mnv3
    gc.collect()
    if device.type == "mps":
        torch.mps.empty_cache()

    # 2. ConvNeXt-Tiny (IMAGENET1K_V1, 768-d LayerNorm penultimate)
    cnx_weights = models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1
    cnx = models.convnext_tiny(weights=cnx_weights)
    cnx.classifier[2] = nn.Identity()
    cnx = cnx.to(device)
    cnx_tf = cnx_weights.transforms()

    paw_cnx, t_paw_cnx = _extract_backbone(cnx, cnx_tf, paw_paths, device, batch_size=batch_size)
    np.save(EMB_DIR / "paw_train_convnext.npy", paw_cnx)

    paw_400_cnx, t_paw_400_cnx = _extract_backbone(
        cnx, cnx_tf, paw_paths, device, batch_size=batch_size, max_side=400
    )
    np.save(EMB_DIR / "paw_train_400px_convnext.npy", paw_400_cnx)

    ad_cnx, t_ad_cnx = _extract_backbone(cnx, cnx_tf, ad_prim_paths, device, batch_size=batch_size)
    np.save(EMB_DIR / "ad_train_primary_convnext.npy", ad_cnx)

    stats["models"]["convnext_tiny"] = {
        "weights": "IMAGENET1K_V1 (torchvision BSD-3-Clause)",
        "embedding_dim": int(paw_cnx.shape[1]),
        "paw_train_shape": list(paw_cnx.shape),
        "paw_train_seconds": round(t_paw_cnx, 2),
        "paw_train_img_per_sec": round(len(paw_paths) / t_paw_cnx, 1),
        "paw_train_400px_shape": list(paw_400_cnx.shape),
        "paw_train_400px_seconds": round(t_paw_400_cnx, 2),
        "ad_train_primary_shape": list(ad_cnx.shape),
        "ad_train_primary_seconds": round(t_ad_cnx, 2),
        "ad_train_primary_img_per_sec": round(len(ad_prim_paths) / t_ad_cnx, 1),
    }

    del cnx
    gc.collect()
    if device.type == "mps":
        torch.mps.empty_cache()

    stats["peak_process_rss_mb"] = get_process_peak_rss_mb()
    save_json(ARTIFACTS_PUBLIC_DIR / "embedding_extraction_summary.json", stats)
    return stats
