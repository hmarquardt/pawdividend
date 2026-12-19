#!/usr/bin/env python3
"""Phase 6F — audit the prepared Kaggle dataset snapshot for unnecessary personal information.

Checks (all deterministic, aggregate-only output):
  1. Forbidden-field scan on the four raw CSVs (pet names, address text, coordinates, ZIP codes).
  2. Required-column and row-count check (must still reproduce the harmonised snapshot).
  3. Karlan & List (CC0) column scan: no direct identifiers.
  4. Aggregate JSON scan: no row-level keys / identifier fields.
  5. Optional `--reharmonize`: rebuild the three-shelter episodes from the sanitised CSVs only
     and assert exact parity with the snapshot parquet (deterministic harmonisation).
Writes artifacts/public/phase6f_dataset_pii_audit.json.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / "build" / "kaggle" / "pawdividend-care-runway-data"
MANIFEST = ROOT / "artifacts" / "public" / "phase6d_dataset_manifest.json"
OUT = ROOT / "artifacts" / "public" / "phase6f_dataset_pii_audit.json"

FORBIDDEN_COLUMNS = ("name", "animal_name", "found_location", "crossing", "latitude", "longitude",
                     "geopoint", "sourcezipcode", "jurisdiction", "kennel", "ObjectId",
                     "date_of_birth", "email", "phone", "address")
REQUIRED = {
    "pawdividend_austin_intakes_2013_2025.csv": ["animal_id", "datetime", "intake_type", "intake_condition",
                                                 "animal_type", "sex_upon_intake", "age_upon_intake", "breed"],
    "pawdividend_austin_outcomes_2013_2025.csv": ["animal_id", "datetime", "outcome_type"],
    "pawdividend_long_beach_intakes_outcomes.csv": ["kennel_identity", "animal_type", "sex", "dob", "intake_date",
                                                    "intake_cond", "intake_type", "outcome_date", "outcome_type"],
    "pawdividend_louisville_intake_outcome.csv": ["animalid", "intype", "indate", "outtype", "outdate",
                                                  "animaltype", "sex", "breed"],
}
EXPECTED_ROWS = {"pawdividend_austin_intakes_2013_2025.csv": 173812,
                 "pawdividend_austin_outcomes_2013_2025.csv": 173775,
                 "pawdividend_long_beach_intakes_outcomes.csv": 58582,
                 "pawdividend_louisville_intake_outcome.csv": 65585}
DIRECT_ID_TOKEN = ("email", "phone", "address", "zip", "ssn", "first_name", "last_name", "full_name")
ROW_LEVEL_KEYS = ("animal_key", "petid", "rescuerid", "donor_id", "animal_id", "record_id")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scan_json_keys(obj, hits: set, path: str = ""):
    if isinstance(obj, dict):
        for key, value in obj.items():
            lk = str(key).lower()
            if lk in ROW_LEVEL_KEYS:
                hits.add(f"{path}.{key}")
            scan_json_keys(value, hits, f"{path}.{key}")
    elif isinstance(obj, list):
        for item in obj[:50]:
            scan_json_keys(item, hits, path)


def reharmonize(snapshot_dir: Path, parquet_path: Path) -> dict:
    h53 = _load("h53", ROOT / "scripts" / "53_phase6a1_harmonize_shelters.py")
    snapshot_parquet = pd.read_parquet(parquet_path)
    tmp = Path(tempfile.mkdtemp(prefix="pawdiv-reharm-"))
    try:
        (tmp / "austin_animal_center").mkdir()
        (tmp / "long_beach_animal_shelter").mkdir()
        (tmp / "louisville_animal_services").mkdir()
        shutil.copy(snapshot_dir / "pawdividend_austin_intakes_2013_2025.csv", tmp / "austin_animal_center" / "aac_intakes_2013_2025.csv")
        shutil.copy(snapshot_dir / "pawdividend_austin_outcomes_2013_2025.csv", tmp / "austin_animal_center" / "aac_outcomes_2013_2025.csv")
        shutil.copy(snapshot_dir / "pawdividend_long_beach_intakes_outcomes.csv", tmp / "long_beach_animal_shelter" / "long_beach_animal_shelter_intakes_outcomes.csv")
        shutil.copy(snapshot_dir / "pawdividend_louisville_intake_outcome.csv", tmp / "louisville_animal_services" / "louisville_animal_services_intake_outcome.csv")
        h53.EXT = tmp
        parts = []
        for fn in (h53.load_austin, h53.load_long_beach, h53.load_louisville):
            df, _audit = fn()
            parts.append(df)
        rebuilt = pd.concat(parts, ignore_index=True)
        cols = [c for c in snapshot_parquet.columns if c != "episode_id"]
        rebuilt = rebuilt[cols].reset_index(drop=True)
        reference = snapshot_parquet[cols].reset_index(drop=True)
        equal = bool(rebuilt.shape == reference.shape and rebuilt.equals(reference))
        return {"reharmonized_from_sanitized_csvs": int(len(rebuilt)), "snapshot_parquet_rows": int(len(reference)),
                "identical_to_snapshot_parquet": equal,
                "per_shelter_rows": rebuilt.groupby("shelter").size().astype(int).to_dict()}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=Path, default=STAGE)
    parser.add_argument("--reharmonize", action="store_true")
    args = parser.parse_args()
    started = time.time()
    args.stage = args.stage.resolve()
    manifest = json.loads(MANIFEST.read_text())
    files_report = {}
    forbidden_found = []
    for name in REQUIRED:
        path = args.stage / name
        header = pd.read_csv(path, nrows=0).columns.tolist()
        rows = int(sum(1 for _ in open(path, "rb"))) - 1
        missing_req = [c for c in REQUIRED[name] if c not in header]
        present_forbidden = [c for c in FORBIDDEN_COLUMNS if c in header]
        if present_forbidden:
            forbidden_found.extend(f"{name}:{c}" for c in present_forbidden)
        files_report[name] = {
            "rows": rows, "expected_rows": EXPECTED_ROWS[name], "rows_match": rows == EXPECTED_ROWS[name],
            "columns": header, "required_present": not missing_req, "forbidden_present": present_forbidden,
            "sanitized": True,
        }
    # Karlan & List CC0 microdata
    karlan = pd.read_stata(args.stage / "pawdividend_karlan_list_AER_merged.dta", convert_categoricals=False)
    kcol = [c.lower() for c in karlan.columns]
    karlan_hits = [c for c in kcol if any(tok in c for tok in DIRECT_ID_TOKEN)]
    karlan_report = {"rows": int(len(karlan)), "columns": int(karlan.shape[1]), "direct_identifier_columns": karlan_hits,
                     "note": "CC0 1.0 as published; donor-level covariates (treatment arms, gift amounts, census-block aggregates) — no names, addresses, emails, phones or other direct identifiers; retained unchanged for the donor-matching experiment."}
    # aggregate JSON scan
    agg_hits, agg_files = set(), []
    for path in sorted(args.stage.glob("pawdividend_agg_*.json")):
        scan_json_keys(json.loads(path.read_text()), agg_hits, path.name)
        agg_files.append(path.name)
    # model artifact keys
    model = json.loads((args.stage / "pawdividend_model_care_runway_release_v1.json").read_text())
    model_keys = sorted(model.keys())[:12]
    report = {
        "phase": "6F",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_version": manifest["snapshot_version"],
        "snapshot_directory": (str(args.stage.relative_to(ROOT)) if args.stage.is_relative_to(ROOT) else str(args.stage)),
        "snapshot_total_bytes": int(sum(p.stat().st_size for p in args.stage.iterdir() if p.is_file())),
        "forbidden_columns_found": forbidden_found,
        "raw_csvs": files_report,
        "karlan_list": karlan_report,
        "aggregate_json_files_scanned": agg_files,
        "aggregate_row_level_keys_found": sorted(agg_hits),
        "model_artifact_top_level_keys": model_keys,
        "checks": {
            "no_forbidden_columns_in_raw_csvs": not forbidden_found,
            "required_columns_present": all(v["required_present"] for v in files_report.values()),
            "row_counts_unchanged": all(v["rows_match"] for v in files_report.values()),
            "karlan_no_direct_identifiers": not karlan_hits,
            "aggregates_no_row_level_keys": not agg_hits,
        },
    }
    if args.reharmonize:
        report["reharmonization"] = reharmonize(args.stage, args.stage / "pawdividend_shelter_episodes_three_shelters.parquet")
        report["checks"]["reharmonization_identical"] = report["reharmonization"]["identical_to_snapshot_parquet"]
    report["checks_passed"] = sum(1 for v in report["checks"].values() if v)
    report["checks_total"] = len(report["checks"])
    report["runtime_seconds"] = round(time.time() - started, 1)
    OUT.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(f"{report['checks_passed']}/{report['checks_total']} sanitisation checks passed -> {OUT}")
    print(json.dumps(report["checks"], indent=1))
    return 0 if all(report["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
