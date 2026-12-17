"""Authorized acquisition, checksum verification, and aggregate summary of external open datasets."""

from __future__ import annotations

import json
import ssl
import urllib.request
from pathlib import Path
from typing import Any

import certifi
import numpy as np
import pandas as pd

from aifurgood.config import ARTIFACTS_PUBLIC_DIR, EXTERNAL_DATA_DIR
from aifurgood.governance import md5_file, save_json, sha256_file, utc_now_iso

KARLAN_DATAVERSE_META_URL = (
    "https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi:10.7910/DVN/27853"
)
KARLAN_DTA_URL = (
    "https://raw.githubusercontent.com/gsbDBI/ExperimentData/master/Charitable/RawData/AER%20merged.dta"
)
KARLAN_EXPECTED_DTA_BYTES = 5367918
KARLAN_EXPECTED_ROWS = 50083

AUSTIN_DATASETS = [
    {
        "key": "intakes",
        "filename": "aac_intakes_2013_2025.csv",
        "resource_id": "wter-evkm",
        "metadata_url": "https://data.austintexas.gov/api/views/wter-evkm.json",
        "soda_csv_url": "https://data.austintexas.gov/resource/wter-evkm.csv",
        "soda_count_url": "https://data.austintexas.gov/resource/wter-evkm.json?$select=count(*)",
    },
    {
        "key": "outcomes",
        "filename": "aac_outcomes_2013_2025.csv",
        "resource_id": "9t4d-g238",
        "metadata_url": "https://data.austintexas.gov/api/views/9t4d-g238.json",
        "soda_csv_url": "https://data.austintexas.gov/resource/9t4d-g238.csv",
        "soda_count_url": "https://data.austintexas.gov/resource/9t4d-g238.json?$select=count(*)",
    },
]


_SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def _download_file(url: str, dest: Path, timeout: int = 120) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(
        url, headers={"User-Agent": "AIFurGood-Research/0.1 (Python urllib)"}
    )
    with (
        urllib.request.urlopen(req, timeout=timeout, context=_SSL_CONTEXT) as resp,
        dest.open("wb") as out,
    ):
        while True:
            chunk = resp.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)


def _fetch_json(url: str, timeout: int = 60) -> Any:
    req = urllib.request.Request(
        url, headers={"User-Agent": "AIFurGood-Research/0.1 (Python urllib)"}
    )
    with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CONTEXT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _download_soda_paginated_csv(
    base_csv_url: str, count_url: str, dest: Path, page_size: int = 50000
) -> int:
    """Download all pages of a Socrata SODA CSV endpoint ordered by :id."""
    count_resp = _fetch_json(count_url)
    expected_rows = int(count_resp[0]["count"])
    dest.parent.mkdir(parents=True, exist_ok=True)

    wrote_header = False
    offset = 0
    lines_written = 0
    with dest.open("wb") as out:
        while offset < expected_rows:
            page_url = f"{base_csv_url}?$limit={page_size}&$offset={offset}&$order=:id"
            req = urllib.request.Request(
                page_url, headers={"User-Agent": "AIFurGood-Research/0.1 (Python urllib)"}
            )
            with urllib.request.urlopen(req, timeout=180, context=_SSL_CONTEXT) as resp:
                raw_lines = resp.read().splitlines(keepends=True)
            if not raw_lines:
                break
            header, data_lines = raw_lines[0], raw_lines[1:]
            if not wrote_header:
                out.write(header)
                wrote_header = True
            for ln in data_lines:
                out.write(ln)
            lines_written += len(data_lines)
            if len(data_lines) < page_size:
                break
            offset += page_size

    return expected_rows


def acquire_karlan_list(force_download: bool = False) -> dict[str, Any]:
    """Acquire Karlan & List (2007) CC0-1.0 Stata dataset and verify Dataverse metadata."""
    out_dir = EXTERNAL_DATA_DIR / "karlan_list_2007"
    out_dir.mkdir(parents=True, exist_ok=True)

    meta_path = out_dir / "dataverse_metadata.json"
    if force_download or not meta_path.exists():
        _download_file(KARLAN_DATAVERSE_META_URL, meta_path)
    with meta_path.open("r", encoding="utf-8") as f:
        meta = json.load(f)

    latest = meta["data"]["latestVersion"]
    license_info = latest.get("license", {})
    if license_info.get("rightsIdentifier") != "CC0-1.0":
        raise RuntimeError(f"Unexpected license for Karlan & List: {license_info}")

    # Verify expected originalFileSize from Dataverse metadata for file ID 2507132
    dv_file = next(
        (
            f["dataFile"]
            for f in latest.get("files", [])
            if f.get("dataFile", {}).get("id") == 2507132
        ),
        None,
    )
    if dv_file is None or dv_file.get("originalFileSize") != KARLAN_EXPECTED_DTA_BYTES:
        raise RuntimeError(f"Unexpected Dataverse file metadata: {dv_file}")

    dest = out_dir / "AER merged.dta"
    if force_download or not dest.exists():
        _download_file(KARLAN_DTA_URL, dest)

    actual_bytes = dest.stat().st_size
    if actual_bytes != KARLAN_EXPECTED_DTA_BYTES:
        raise ValueError(
            f"Size mismatch for {dest.name}: expected {KARLAN_EXPECTED_DTA_BYTES}, got {actual_bytes}"
        )

    return {
        "dataset_id": "karlan_list_2007",
        "title": "Replication data for: Does Price Matter in Charitable Giving? Evidence from a Large-Scale Natural Field Experiment",
        "persistent_id": "doi:10.7910/DVN/27853",
        "authoritative_repository": "Harvard Dataverse",
        "license": license_info.get("name"),
        "license_spdx": license_info.get("rightsIdentifier"),
        "license_url": license_info.get("uri"),
        "provenance_note": (
            "License (CC0-1.0) and originalFileSize (5,367,918 bytes) verified against Harvard Dataverse API "
            "doi:10.7910/DVN/27853. Direct Dataverse API download requires interactive guestbookID 80 and "
            "openICPSR doi:10.3886/E113224V1 requires login; therefore the exact size-matched unmodified "
            "CC0 Stata file AER merged.dta was acquired from Stanford GSB's public gsbDBI/ExperimentData mirror."
        ),
        "acquired_utc": utc_now_iso(),
        "files": [
            {
                "filename": dest.name,
                "path": str(dest.relative_to(EXTERNAL_DATA_DIR.parent.parent)),
                "source_url": KARLAN_DTA_URL,
                "dataverse_file_id": 2507132,
                "dataverse_unf": dv_file.get("UNF"),
                "size_bytes": actual_bytes,
                "size_verified_against_dataverse": True,
                "md5": md5_file(dest),
                "sha256": sha256_file(dest),
            }
        ],
    }


def acquire_austin_animal_center(force_download: bool = False) -> dict[str, Any]:
    """Download Austin Animal Center historical Intakes & Outcomes (Public Domain) via SODA."""
    out_dir = EXTERNAL_DATA_DIR / "austin_animal_center"
    out_dir.mkdir(parents=True, exist_ok=True)

    file_records = []
    for item in AUSTIN_DATASETS:
        meta_path = out_dir / f"{Path(item['filename']).stem}_metadata.json"
        if force_download or not meta_path.exists():
            _download_file(item["metadata_url"], meta_path)
        with meta_path.open("r", encoding="utf-8") as f:
            meta = json.load(f)
        lic_id = meta.get("licenseId")
        if lic_id != "PUBLIC_DOMAIN":
            raise RuntimeError(f"Unexpected Austin licenseId for {item['filename']}: {lic_id}")

        dest = out_dir / item["filename"]
        if force_download or not dest.exists():
            expected_rows = _download_soda_paginated_csv(
                item["soda_csv_url"], item["soda_count_url"], dest
            )
        else:
            count_resp = _fetch_json(item["soda_count_url"])
            expected_rows = int(count_resp[0]["count"])

        actual_rows = len(pd.read_csv(dest, usecols=[0], low_memory=False))
        if actual_rows != expected_rows:
            raise ValueError(
                f"Austin row count mismatch for {dest.name}: expected {expected_rows}, got {actual_rows}"
            )

        file_records.append(
            {
                "filename": item["filename"],
                "path": str(dest.relative_to(EXTERNAL_DATA_DIR.parent.parent)),
                "resource_id": item["resource_id"],
                "source_url": item["soda_csv_url"],
                "metadata_url": item["metadata_url"],
                "socrata_name": meta.get("name"),
                "license_id": lic_id,
                "expected_soda_row_count": expected_rows,
                "actual_csv_row_count": actual_rows,
                "size_bytes": dest.stat().st_size,
                "md5": md5_file(dest),
                "sha256": sha256_file(dest),
            }
        )

    return {
        "dataset_id": "austin_animal_center_2013_2025",
        "title": "Austin Animal Center Historical Intakes and Outcomes (10/01/2013 to 05/05/2025)",
        "source_repository": "City of Austin Open Data Portal (data.austintexas.gov)",
        "license": "Public Domain",
        "license_spdx": "PUBLIC_DOMAIN",
        "provenance_note": (
            "Acquired via paginated Socrata SODA /resource/{id}.csv endpoint ordered by :id "
            "after /api/views/{id}/rows.csv returned HTTP 410 Gone (deprecated Dec 2026)."
        ),
        "acquired_utc": utc_now_iso(),
        "files": file_records,
    }


def _summarize_karlan_list() -> dict[str, Any]:
    path = EXTERNAL_DATA_DIR / "karlan_list_2007" / "AER merged.dta"
    df = pd.read_stata(path, convert_categoricals=False)
    n = len(df)
    if n != KARLAN_EXPECTED_ROWS:
        raise ValueError(f"Expected {KARLAN_EXPECTED_ROWS} Karlan & List rows, got {n}")

    # Ratio indicators: ratio2 and ratio3 exist cleanly, or ratio column
    if "ratio2" in df.columns and "ratio3" in df.columns:
        is_r2 = df["ratio2"] == 1
        is_r3 = df["ratio3"] == 1
        is_r1 = (df["treatment"] == 1) & (~is_r2) & (~is_r3)
    else:
        ratio_series = pd.to_numeric(df["ratio"], errors="coerce")
        is_r1 = (df["treatment"] == 1) & (ratio_series == 1)
        is_r2 = (df["treatment"] == 1) & (ratio_series == 2)
        is_r3 = (df["treatment"] == 1) & (ratio_series == 3)

    control_mask = df["treatment"] == 0
    treat_mask = df["treatment"] == 1

    def _arm_stats(sub: pd.DataFrame, ratio_mult: float | None, label: str) -> dict[str, Any]:
        k = len(sub)
        gave = sub["gave"].astype(float)
        amt = sub["amount"].astype(float)
        resp_rate = float(gave.mean())
        resp_se = float(np.sqrt(resp_rate * (1.0 - resp_rate) / k))
        mean_amt = float(amt.mean())
        amt_se = float(amt.std(ddof=1) / np.sqrt(k))
        cond_amt = amt[gave == 1.0]
        donor_per_1k = 1000.0 * mean_amt
        sponsor_per_1k = donor_per_1k * ratio_mult if ratio_mult is not None else None
        return {
            "arm": label,
            "n": int(k),
            "match_ratio": ratio_mult,
            "response_rate": round(resp_rate, 6),
            "response_rate_pct": round(100.0 * resp_rate, 4),
            "response_rate_se": round(resp_se, 6),
            "response_rate_ci95": [
                round(resp_rate - 1.96 * resp_se, 6),
                round(resp_rate + 1.96 * resp_se, 6),
            ],
            "mean_donation_usd": round(mean_amt, 4),
            "mean_donation_se": round(amt_se, 4),
            "mean_donation_ci95": [
                round(mean_amt - 1.96 * amt_se, 4),
                round(mean_amt + 1.96 * amt_se, 4),
            ],
            "conditional_mean_donation_usd": round(float(cond_amt.mean()), 4)
            if len(cond_amt) > 0
            else 0.0,
            "donor_usd_per_1000_solicitations": round(donor_per_1k, 2),
            "uncapped_sponsor_match_usd_per_1000": round(sponsor_per_1k, 2)
            if sponsor_per_1k is not None
            else None,
        }

    ctrl = _arm_stats(df[control_mask], 0.0, "Control (No Match)")
    pooled_t = _arm_stats(df[treat_mask], None, "Any Match (Pooled)")
    r1 = _arm_stats(df[is_r1], 1.0, "1:1 Match")
    r2 = _arm_stats(df[is_r2], 2.0, "2:1 Match")
    r3 = _arm_stats(df[is_r3], 3.0, "3:1 Match")

    for arm in (r1, r2, r3):
        inc = arm["donor_usd_per_1000_solicitations"] - ctrl["donor_usd_per_1000_solicitations"]
        arm["incremental_donor_usd_per_1000_vs_control"] = round(inc, 2)
        sp = arm["uncapped_sponsor_match_usd_per_1000"]
        arm["incremental_donor_usd_per_sponsor_dollar"] = (
            round(inc / sp, 4) if sp and sp > 0 else None
        )

    # Pre-treatment covariate balance check
    balance_cols = [c for c in ["freq", "years", "hpa", "mrm2", "median_hhincome"] if c in df.columns]
    balance = {}
    for col in balance_cols:
        c_vals = pd.to_numeric(df.loc[control_mask, col], errors="coerce").dropna()
        t_vals = pd.to_numeric(df.loc[treat_mask, col], errors="coerce").dropna()
        pooled_sd = np.sqrt(0.5 * (c_vals.var(ddof=1) + t_vals.var(ddof=1)))
        smd = (t_vals.mean() - c_vals.mean()) / pooled_sd if pooled_sd > 0 else 0.0
        balance[col] = {
            "control_mean": round(float(c_vals.mean()), 4),
            "treatment_mean": round(float(t_vals.mean()), 4),
            "standardized_mean_diff": round(float(smd), 4),
            "control_null_pct": round(100.0 * float(df.loc[control_mask, col].isna().mean()), 3),
            "treatment_null_pct": round(100.0 * float(df.loc[treat_mask, col].isna().mean()), 3),
        }

    return {
        "evidence_type": "observed",
        "row_count": int(n),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "null_counts": {c: int(df[c].isna().sum()) for c in df.columns},
        "arm_replication_table": [ctrl, pooled_t, r1, r2, r3],
        "covariate_balance_treatment_vs_control": balance,
    }


def _summarize_austin() -> dict[str, Any]:
    in_path = EXTERNAL_DATA_DIR / "austin_animal_center" / "aac_intakes_2013_2025.csv"
    out_path = EXTERNAL_DATA_DIR / "austin_animal_center" / "aac_outcomes_2013_2025.csv"
    in_df = pd.read_csv(in_path, low_memory=False)
    out_df = pd.read_csv(out_path, low_memory=False)

    in_dates = pd.to_datetime(in_df["datetime"], errors="coerce", format="mixed", utc=True)
    out_dates = pd.to_datetime(out_df["datetime"], errors="coerce", format="mixed", utc=True)

    in_ids = set(in_df["animal_id"].dropna().astype(str))
    out_ids = set(out_df["animal_id"].dropna().astype(str))

    in_vc = in_df["animal_id"].value_counts()
    out_vc = out_df["animal_id"].value_counts()

    return {
        "evidence_type": "observed",
        "intakes": {
            "row_count": int(len(in_df)),
            "column_count": int(len(in_df.columns)),
            "columns": list(in_df.columns),
            "unique_animal_ids": len(in_ids),
            "animals_with_repeat_intakes": int((in_vc > 1).sum()),
            "date_min_utc": str(in_dates.min()),
            "date_max_utc": str(in_dates.max()),
            "null_counts": {c: int(in_df[c].isna().sum()) for c in in_df.columns},
            "animal_type_counts": {
                str(k): int(v) for k, v in in_df["animal_type"].value_counts().items()
            },
            "intake_type_counts": {
                str(k): int(v) for k, v in in_df["intake_type"].value_counts().items()
            },
        },
        "outcomes": {
            "row_count": int(len(out_df)),
            "column_count": int(len(out_df.columns)),
            "columns": list(out_df.columns),
            "unique_animal_ids": len(out_ids),
            "animals_with_repeat_outcomes": int((out_vc > 1).sum()),
            "date_min_utc": str(out_dates.min()),
            "date_max_utc": str(out_dates.max()),
            "null_counts": {c: int(out_df[c].isna().sum()) for c in out_df.columns},
            "animal_type_counts": {
                str(k): int(v) for k, v in out_df["animal_type"].value_counts().items()
            },
            "outcome_type_counts": {
                str(k): int(v)
                for k, v in out_df["outcome_type"].fillna("<NA>").value_counts().items()
            },
        },
        "cross_table": {
            "shared_animal_ids": len(in_ids & out_ids),
            "intakes_only_animal_ids": len(in_ids - out_ids),
            "outcomes_only_animal_ids": len(out_ids - in_ids),
        },
    }


def run_external_acquisition(force_download: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """Acquire verified external datasets, save manifest, and compute aggregate summaries."""
    karlan_manifest = acquire_karlan_list(force_download=force_download)
    austin_manifest = acquire_austin_animal_center(force_download=force_download)

    manifest = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "datasets": [karlan_manifest, austin_manifest],
    }
    summary = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "karlan_list_2007": _summarize_karlan_list(),
        "austin_animal_center_2013_2025": _summarize_austin(),
    }

    save_json(ARTIFACTS_PUBLIC_DIR / "external_data_manifest.json", manifest)
    save_json(ARTIFACTS_PUBLIC_DIR / "external_data_summary.json", summary)
    return manifest, summary
