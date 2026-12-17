"""Recursive dataset inventory, integrity validation, and PII-safe aggregate reporting."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import psutil
from PIL import Image

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    DATA_DIR,
    PAWPULARITY_DIR,
    PROJECT_ROOT,
)
from aifurgood.governance import save_json, sha256_file, utc_now_iso

ARCHIVE_EXTS = {".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar"}

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_PATTERN = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+?60[-.\s]?1[0-9][-.\s]?\d{3,4}[-.\s]?\d{4}|(?:\+?60[-.\s]?[2-9]|0[1-9])[-.\s]?\d{6,8})(?!\d)"
)
HANDLE_PATTERN = re.compile(r"(?<![A-Za-z0-9._%+-])@[A-Za-z0-9_]{2,}\b")


def _inspect_image_worker(path_str: str) -> dict[str, Any]:
    """Validate a single image file and return size, dimensions, format, mode, and SHA-256."""
    path = Path(path_str)
    size = path.stat().st_size
    if size == 0:
        return {
            "name": path.name,
            "size": 0,
            "valid": False,
            "zero_byte": True,
            "error": "zero_byte",
        }
    sha = sha256_file(path)
    try:
        with Image.open(path) as img:
            img.verify()
        with Image.open(path) as img2:
            width, height = img2.size
            fmt = img2.format
            mode = img2.mode
        return {
            "name": path.name,
            "size": size,
            "valid": True,
            "zero_byte": False,
            "sha256": sha,
            "width": int(width),
            "height": int(height),
            "format": fmt,
            "mode": mode,
        }
    except Exception as exc:  # pragma: no cover - defensive corruption guard
        return {
            "name": path.name,
            "size": size,
            "valid": False,
            "zero_byte": False,
            "sha256": sha,
            "error": type(exc).__name__,
        }


def _inspect_json_worker(path_str: str) -> dict[str, Any]:
    """Validate a single JSON file and return validity and top-level keys."""
    path = Path(path_str)
    size = path.stat().st_size
    if size == 0:
        return {"name": path.name, "size": 0, "valid": False, "zero_byte": True, "keys": []}
    try:
        with path.open("r", encoding="utf-8") as f:
            obj = json.load(f)
        keys = sorted(obj.keys()) if isinstance(obj, dict) else [f"__type_{type(obj).__name__}"]
        return {"name": path.name, "size": size, "valid": True, "zero_byte": False, "keys": keys}
    except Exception as exc:  # pragma: no cover
        return {
            "name": path.name,
            "size": size,
            "valid": False,
            "zero_byte": False,
            "keys": [],
            "error": type(exc).__name__,
        }


def _directory_tree_stats(root: Path) -> dict[str, Any]:
    """Collect subdirectory file counts, byte totals, and extension counts."""
    ext_counts: Counter[str] = Counter()
    ext_bytes: Counter[str] = Counter()
    subdir_counts: Counter[str] = Counter()
    subdir_bytes: Counter[str] = Counter()
    archives: list[str] = []
    total_files = 0
    total_bytes = 0

    for p in root.rglob("*"):
        if p.is_file():
            rel = p.relative_to(root)
            top = rel.parts[0] if len(rel.parts) > 1 else "."
            sz = p.stat().st_size
            ext = p.suffix.lower() or "<no_ext>"
            total_files += 1
            total_bytes += sz
            ext_counts[ext] += 1
            ext_bytes[ext] += sz
            subdir_counts[top] += 1
            subdir_bytes[top] += sz
            if ext in ARCHIVE_EXTS or p.name.lower().endswith(".tar.gz"):
                archives.append(rel.as_posix())

    return {
        "root": str(root.relative_to(PROJECT_ROOT)),
        "total_files": total_files,
        "total_bytes": total_bytes,
        "total_gb": round(total_bytes / (1024**3), 4),
        "archives_found": sorted(archives),
        "by_extension": {
            k: {"file_count": ext_counts[k], "total_bytes": ext_bytes[k]}
            for k in sorted(ext_counts)
        },
        "by_subdirectory": {
            k: {"file_count": subdir_counts[k], "total_bytes": subdir_bytes[k]}
            for k in sorted(subdir_counts)
        },
    }


def _summarize_csv(path: Path, id_col: str, target_col: str | None) -> dict[str, Any]:
    df = pd.read_csv(path)
    exact_dup_rows = int(df.duplicated().sum())
    dup_ids = int(df[id_col].duplicated().sum()) if id_col in df.columns else None
    feature_cols = [c for c in df.columns if c not in {id_col, target_col}]
    dup_feature_rows = int(df.duplicated(subset=feature_cols).sum()) if feature_cols else 0
    return {
        "file": str(path.relative_to(PROJECT_ROOT)),
        "size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "id_column": id_col,
        "unique_id_count": int(df[id_col].nunique(dropna=True)) if id_col in df.columns else None,
        "duplicate_id_count": dup_ids,
        "exact_duplicate_row_count": exact_dup_rows,
        "duplicate_feature_vector_count": dup_feature_rows,
        "target_column": target_col if target_col and target_col in df.columns else None,
        "null_counts": {col: int(df[col].isna().sum()) for col in df.columns},
    }


def _process_images(directory: Path, max_workers: int = 6) -> list[dict[str, Any]]:
    files = sorted(str(p) for p in directory.iterdir() if p.is_file())
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(_inspect_image_worker, files, chunksize=128))


def _process_jsons(directory: Path, max_workers: int = 6) -> list[dict[str, Any]]:
    files = sorted(str(p) for p in directory.iterdir() if p.is_file())
    with ProcessPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(_inspect_json_worker, files, chunksize=128))


def _aggregate_image_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    widths = [r["width"] for r in results if r["valid"]]
    heights = [r["height"] for r in results if r["valid"]]
    sizes = [r["size"] for r in results]
    formats = Counter(r.get("format") for r in results if r["valid"])
    modes = Counter(r.get("mode") for r in results if r["valid"])
    corrupt = sum(1 for r in results if not r["valid"])
    zero_byte = sum(1 for r in results if r.get("zero_byte"))
    sha_counts = Counter(r["sha256"] for r in results if "sha256" in r)
    dup_hashes = sum(1 for _, c in sha_counts.items() if c > 1)
    dup_files = sum(c - 1 for _, c in sha_counts.items() if c > 1)

    return {
        "file_count": len(results),
        "valid_count": len(results) - corrupt,
        "corrupt_count": corrupt,
        "zero_byte_count": zero_byte,
        "unique_sha256_count": len(sha_counts),
        "duplicate_sha256_groups": dup_hashes,
        "excess_duplicate_files": dup_files,
        "formats": dict(sorted(formats.items())),
        "modes": dict(sorted(modes.items())),
        "file_size_bytes": {
            "min": int(min(sizes)) if sizes else 0,
            "median": float(np.median(sizes)) if sizes else 0.0,
            "max": int(max(sizes)) if sizes else 0,
            "total": int(sum(sizes)),
        },
        "width_quantiles": {
            "min": int(min(widths)) if widths else 0,
            "p25": float(np.percentile(widths, 25)) if widths else 0.0,
            "median": float(np.median(widths)) if widths else 0.0,
            "p75": float(np.percentile(widths, 75)) if widths else 0.0,
            "max": int(max(widths)) if widths else 0,
        },
        "height_quantiles": {
            "min": int(min(heights)) if heights else 0,
            "p25": float(np.percentile(heights, 25)) if heights else 0.0,
            "median": float(np.median(heights)) if heights else 0.0,
            "p75": float(np.percentile(heights, 75)) if heights else 0.0,
            "max": int(max(heights)) if heights else 0,
        },
    }


def _aggregate_json_results(results: list[dict[str, Any]]) -> dict[str, Any]:
    valid = sum(1 for r in results if r["valid"])
    corrupt = len(results) - valid
    zero_byte = sum(1 for r in results if r.get("zero_byte"))
    key_counts: Counter[str] = Counter()
    for r in results:
        for k in r["keys"]:
            key_counts[k] += 1
    return {
        "file_count": len(results),
        "valid_count": valid,
        "corrupt_count": corrupt,
        "zero_byte_count": zero_byte,
        "top_level_key_frequencies": dict(sorted(key_counts.items())),
    }


def _adoption_pii_scan(df: pd.DataFrame) -> dict[str, Any]:
    """Count regex PII matches locally without returning any matched text."""
    n = len(df)
    names = df["Name"].fillna("").astype(str)
    descs = df["Description"].fillna("").astype(str)
    rescuers = df["RescuerID"].fillna("").astype(str)

    def _counts(series: pd.Series) -> dict[str, Any]:
        non_empty = int((series.str.strip() != "").sum())
        email = int(series.apply(lambda s: bool(EMAIL_PATTERN.search(s))).sum())
        url = int(series.apply(lambda s: bool(URL_PATTERN.search(s))).sum())
        phone = int(series.apply(lambda s: bool(PHONE_PATTERN.search(s))).sum())
        handle = int(series.apply(lambda s: bool(HANDLE_PATTERN.search(s))).sum())
        return {
            "non_empty_count": non_empty,
            "non_empty_pct": round(100.0 * non_empty / n, 3) if n else 0.0,
            "email_match_count": email,
            "url_match_count": url,
            "phone_match_count": phone,
            "at_handle_match_count": handle,
        }

    return {
        "record_count": n,
        "Name": _counts(names),
        "Description": _counts(descs),
        "RescuerID": {
            "unique_count": int(rescuers.nunique()),
            "appears_hashed_hex32": bool(rescuers.str.fullmatch(r"[0-9a-f]{32}").all()),
        },
        "potential_identifying_fields": [
            "RescuerID (32-char hex identifier linking listings to individual rescuers/shelters)",
            "Name (free-text pet name; occasionally contains shelter/contact annotations)",
            "Description (free-text listing narrative; contains phone numbers, URLs, emails, and @handles)",
            "Images & Vision OCR/Metadata (photos or textAnnotation may show watermarks, shelter banners, or phone numbers)",
        ],
    }


def _audit_lookup_tables() -> dict[str, Any]:
    groups = {
        "breed_labels": [
            "breed_labels.csv",
            "BreedLabels.csv",
            "PetFinder-BreedLabels.csv",
        ],
        "color_labels": [
            "color_labels.csv",
            "ColorLabels.csv",
            "PetFinder-ColorLabels.csv",
        ],
        "state_labels": [
            "state_labels.csv",
            "StateLabels.csv",
            "PetFinder-StateLabels.csv",
        ],
    }
    out: dict[str, Any] = {}
    for group_name, filenames in groups.items():
        entries = []
        hashes = set()
        for fn in filenames:
            p = ADOPTION_DIR / fn
            exists = p.exists()
            sha = sha256_file(p) if exists else None
            rows = int(len(pd.read_csv(p))) if exists else None
            if sha:
                hashes.add(sha)
            entries.append(
                {
                    "filename": fn,
                    "exists": exists,
                    "size_bytes": p.stat().st_size if exists else None,
                    "row_count": rows,
                    "sha256": sha,
                }
            )
        out[group_name] = {
            "all_byte_identical": len(hashes) == 1 and len(entries) == 3,
            "files": entries,
        }
    return out


def _audit_adoption_associations(
    df: pd.DataFrame,
    image_results: list[dict[str, Any]],
    metadata_results: list[dict[str, Any]],
    sentiment_results: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]]:
    pet_ids = set(df["PetID"].astype(str))
    photo_amt_map = dict(zip(df["PetID"].astype(str), df["PhotoAmt"].astype(int)))

    img_by_pet: dict[str, list[str]] = defaultdict(list)
    orphaned_images: list[str] = []
    malformed_image_names: list[str] = []
    for r in image_results:
        stem = Path(r["name"]).stem
        if "-" not in stem:
            malformed_image_names.append(r["name"])
            continue
        pid, _ = stem.rsplit("-", 1)
        if pid in pet_ids:
            img_by_pet[pid].append(r["name"])
        else:
            orphaned_images.append(r["name"])

    meta_by_pet: dict[str, list[str]] = defaultdict(list)
    orphaned_meta: list[str] = []
    for r in metadata_results:
        stem = Path(r["name"]).stem
        if "-" not in stem:
            continue
        pid, _ = stem.rsplit("-", 1)
        if pid in pet_ids:
            meta_by_pet[pid].append(r["name"])
        else:
            orphaned_meta.append(r["name"])

    sent_pets: set[str] = set()
    orphaned_sent: list[str] = []
    for r in sentiment_results:
        pid = Path(r["name"]).stem
        if pid in pet_ids:
            sent_pets.add(pid)
        else:
            orphaned_sent.append(r["name"])

    photo_exact = 0
    photo_gt_files = 0
    photo_lt_files = 0
    records_with_zero_files = 0
    records_with_photoamt_zero = 0
    for pid, declared in photo_amt_map.items():
        actual = len(img_by_pet.get(pid, []))
        if actual == 0:
            records_with_zero_files += 1
        if declared == 0:
            records_with_photoamt_zero += 1
        if declared == actual:
            photo_exact += 1
        elif declared > actual:
            photo_gt_files += 1
        else:
            photo_lt_files += 1

    # Check image vs metadata 1-to-1 correspondence
    img_stems = {Path(r["name"]).stem for r in image_results}
    meta_stems = {Path(r["name"]).stem for r in metadata_results}

    # Description duplicates via SHA-256 of normalized string
    norm_desc = df["Description"].fillna("").astype(str).str.strip().str.lower()
    non_empty_desc = norm_desc[norm_desc != ""]
    desc_hashes = non_empty_desc.apply(lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest())
    desc_hash_counts = desc_hashes.value_counts()
    dup_desc_groups = int((desc_hash_counts > 1).sum())
    dup_desc_records = int(desc_hash_counts[desc_hash_counts > 1].sum())

    summary = {
        "record_count": len(df),
        "records_with_at_least_1_image_file": len(img_by_pet),
        "records_with_0_image_files": records_with_zero_files,
        "records_with_photoamt_eq_0": records_with_photoamt_zero,
        "photoamt_vs_disk_files": {
            "exact_match": photo_exact,
            "photoamt_gt_disk_files": photo_gt_files,
            "photoamt_lt_disk_files": photo_lt_files,
        },
        "orphaned_image_file_count": len(orphaned_images),
        "malformed_image_filename_count": len(malformed_image_names),
        "records_with_metadata_json": len(meta_by_pet),
        "records_without_metadata_json": len(df) - len(meta_by_pet),
        "orphaned_metadata_file_count": len(orphaned_meta),
        "image_stems_missing_metadata": len(img_stems - meta_stems),
        "metadata_stems_missing_image": len(meta_stems - img_stems),
        "records_with_sentiment_json": len(sent_pets),
        "records_without_sentiment_json": len(df) - len(sent_pets),
        "orphaned_sentiment_file_count": len(orphaned_sent),
        "non_empty_description_count": int(len(non_empty_desc)),
        "duplicate_normalized_description_groups": dup_desc_groups,
        "records_sharing_normalized_description": dup_desc_records,
    }
    private_diag = {
        "orphaned_images": orphaned_images,
        "malformed_image_names": malformed_image_names,
        "orphaned_metadata": orphaned_meta,
        "orphaned_sentiment": orphaned_sent,
        "corrupt_images": [r["name"] for r in image_results if not r["valid"]],
        "corrupt_metadata": [r["name"] for r in metadata_results if not r["valid"]],
        "corrupt_sentiment": [r["name"] for r in sentiment_results if not r["valid"]],
    }
    return summary, private_diag


def run_inventory(max_workers: int = 6) -> dict[str, Any]:
    """Run full recursive inventory across competition datasets and save aggregate JSON."""
    disk = shutil.disk_usage(DATA_DIR)
    vm = psutil.virtual_memory()

    adoption_tree = _directory_tree_stats(ADOPTION_DIR)
    paw_tree = _directory_tree_stats(PAWPULARITY_DIR)

    # Tabular summaries
    adoption_train_csv = ADOPTION_DIR / "train" / "train.csv"
    adoption_test_csv = ADOPTION_DIR / "test" / "test.csv"
    adoption_sub_csv = ADOPTION_DIR / "test" / "sample_submission.csv"

    paw_train_csv = PAWPULARITY_DIR / "train.csv"
    paw_test_csv = PAWPULARITY_DIR / "test.csv"
    paw_sub_csv = PAWPULARITY_DIR / "sample_submission.csv"

    adoption_train_df = pd.read_csv(adoption_train_csv)
    adoption_test_df = pd.read_csv(adoption_test_csv)
    paw_train_df = pd.read_csv(paw_train_csv)
    paw_test_df = pd.read_csv(paw_test_csv)

    # Image & JSON validations
    ad_train_imgs = _process_images(ADOPTION_DIR / "train_images", max_workers=max_workers)
    ad_test_imgs = _process_images(ADOPTION_DIR / "test_images", max_workers=max_workers)
    ad_train_meta = _process_jsons(ADOPTION_DIR / "train_metadata", max_workers=max_workers)
    ad_test_meta = _process_jsons(ADOPTION_DIR / "test_metadata", max_workers=max_workers)
    ad_train_sent = _process_jsons(ADOPTION_DIR / "train_sentiment", max_workers=max_workers)
    ad_test_sent = _process_jsons(ADOPTION_DIR / "test_sentiment", max_workers=max_workers)

    paw_train_imgs = _process_images(PAWPULARITY_DIR / "train", max_workers=max_workers)
    paw_test_imgs = _process_images(PAWPULARITY_DIR / "test", max_workers=max_workers)

    # Associations
    ad_train_assoc, ad_train_priv = _audit_adoption_associations(
        adoption_train_df, ad_train_imgs, ad_train_meta, ad_train_sent
    )
    ad_test_assoc, ad_test_priv = _audit_adoption_associations(
        adoption_test_df, ad_test_imgs, ad_test_meta, ad_test_sent
    )

    # Cross train-test exact image SHA-256 overlap within each competition
    ad_train_hashes = {r["sha256"] for r in ad_train_imgs if "sha256" in r}
    ad_test_hashes = {r["sha256"] for r in ad_test_imgs if "sha256" in r}
    paw_train_hashes = {r["sha256"] for r in paw_train_imgs if "sha256" in r}
    paw_test_hashes = {r["sha256"] for r in paw_test_imgs if "sha256" in r}

    # Pawpularity associations
    paw_train_ids = set(paw_train_df["Id"].astype(str))
    paw_test_ids = set(paw_test_df["Id"].astype(str))
    paw_train_img_ids = {Path(r["name"]).stem for r in paw_train_imgs}
    paw_test_img_ids = {Path(r["name"]).stem for r in paw_test_imgs}

    # Cross train-test ID overlap within each competition
    ad_id_overlap = len(
        set(adoption_train_df["PetID"].astype(str)) & set(adoption_test_df["PetID"].astype(str))
    )
    paw_id_overlap = len(paw_train_ids & paw_test_ids)

    inventory: dict[str, Any] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "environment": {
            "cpu_count_logical": os.cpu_count(),
            "ram_total_gb": round(vm.total / (1024**3), 2),
            "disk_total_gb": round(disk.total / (1024**3), 2),
            "disk_free_gb": round(disk.free / (1024**3), 2),
        },
        "directory_summary": {
            "adoption_prediction_is_empty": adoption_tree["total_files"] == 0,
            "adoption_prediction": adoption_tree,
            "pawpularity_score": paw_tree,
            "combined_competition_files": adoption_tree["total_files"] + paw_tree["total_files"],
            "combined_competition_bytes": adoption_tree["total_bytes"] + paw_tree["total_bytes"],
            "combined_competition_gb": round(
                (adoption_tree["total_bytes"] + paw_tree["total_bytes"]) / (1024**3), 4
            ),
        },
        "adoption_prediction": {
            "provenance": {
                "source": "Kaggle competition petfinder-adoption-prediction (local archive)",
                "license_and_restrictions": "Kaggle competition rules: noncommercial research/competition use only; no redistribution to unregistered third parties.",
            },
            "lookup_tables": _audit_lookup_tables(),
            "tabular": {
                "train": _summarize_csv(adoption_train_csv, "PetID", "AdoptionSpeed"),
                "test": _summarize_csv(adoption_test_csv, "PetID", None),
                "sample_submission": _summarize_csv(adoption_sub_csv, "PetID", "AdoptionSpeed"),
                "train_test_petid_overlap": ad_id_overlap,
            },
            "media_and_json": {
                "train_images": _aggregate_image_results(ad_train_imgs),
                "test_images": _aggregate_image_results(ad_test_imgs),
                "train_test_exact_sha256_image_overlap": len(ad_train_hashes & ad_test_hashes),
                "train_metadata": _aggregate_json_results(ad_train_meta),
                "test_metadata": _aggregate_json_results(ad_test_meta),
                "train_sentiment": _aggregate_json_results(ad_train_sent),
                "test_sentiment": _aggregate_json_results(ad_test_sent),
            },
            "associations": {
                "train": ad_train_assoc,
                "test": ad_test_assoc,
            },
            "pii_scan": {
                "train": _adoption_pii_scan(adoption_train_df),
                "test": _adoption_pii_scan(adoption_test_df),
            },
        },
        "pawpularity_score": {
            "provenance": {
                "source": "Kaggle competition petfinder-pawpularity-score (local archive)",
                "license_and_restrictions": "Kaggle competition rules: noncommercial research/competition use only; no redistribution to unregistered third parties.",
            },
            "tabular": {
                "train": _summarize_csv(paw_train_csv, "Id", "Pawpularity"),
                "test": _summarize_csv(paw_test_csv, "Id", None),
                "sample_submission": _summarize_csv(paw_sub_csv, "Id", "Pawpularity"),
                "train_test_id_overlap": paw_id_overlap,
            },
            "images": {
                "train": _aggregate_image_results(paw_train_imgs),
                "test": _aggregate_image_results(paw_test_imgs),
                "train_test_exact_sha256_image_overlap": len(paw_train_hashes & paw_test_hashes),
            },
            "associations": {
                "train_records_with_image": len(paw_train_ids & paw_train_img_ids),
                "train_records_missing_image": len(paw_train_ids - paw_train_img_ids),
                "train_orphaned_images": len(paw_train_img_ids - paw_train_ids),
                "test_records_with_image": len(paw_test_ids & paw_test_img_ids),
                "test_records_missing_image": len(paw_test_ids - paw_test_img_ids),
                "test_orphaned_images": len(paw_test_img_ids - paw_test_ids),
            },
        },
    }

    # Store per-record diagnostics strictly in private gitignored directory
    private_diagnostics = {
        "generated_utc": inventory["generated_utc"],
        "adoption_train": ad_train_priv,
        "adoption_test": ad_test_priv,
        "pawpularity_corrupt_train_images": [r["name"] for r in paw_train_imgs if not r["valid"]],
        "pawpularity_corrupt_test_images": [r["name"] for r in paw_test_imgs if not r["valid"]],
    }
    save_json(ARTIFACTS_PRIVATE_DIR / "inventory_diagnostics.json", private_diagnostics)
    save_json(ARTIFACTS_PUBLIC_DIR / "data_inventory.json", inventory)
    return inventory
