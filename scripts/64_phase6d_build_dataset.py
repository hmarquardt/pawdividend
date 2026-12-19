#!/usr/bin/env python3
"""Phase 6D — build the checksum-verified Kaggle dataset snapshot.

Packages only redistributable sources (Austin public domain, Long Beach CC BY 4.0,
Louisville PDDL, Karlan & List CC0), the harmonised three-shelter episode snapshot,
public aggregate evidence and the MIT-licensed release model artifact. Sonoma/Dallas
raw records and restricted PetFinder.my records are NOT included.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
STAGE_DEFAULT = ROOT / "build" / "kaggle" / "pawdividend-care-runway-data"
MANIFEST_OUT = ROOT / "artifacts" / "public" / "phase6d_dataset_manifest.json"
SNAPSHOT_VERSION = "v1.1.0"
RELEASE_SHELTERS = ("austin", "long_beach", "louisville")

# Phase 6F privacy sanitisation: only the raw columns required to reproduce the
# harmonised three-shelter episode snapshot (scripts/53_phase6a1_harmonize_shelters.py)
# are redistributed. Withheld: pet names (name / animal_name), location and street
# address text (found_location / crossing), exact coordinates (latitude / longitude /
# geopoint), ZIP / jurisdiction codes (sourcezipcode / jurisdiction), colours, free-text
# reasons, kennel codes, record object ids and administrative flags.
SANITIZE_COLUMNS = {
    "pawdividend_austin_intakes_2013_2025.csv": [
        "animal_id", "datetime", "intake_type", "intake_condition", "animal_type",
        "sex_upon_intake", "age_upon_intake", "breed"],
    "pawdividend_austin_outcomes_2013_2025.csv": ["animal_id", "datetime", "outcome_type"],
    "pawdividend_long_beach_intakes_outcomes.csv": [
        "kennel_identity", "animal_type", "sex", "dob", "intake_date", "intake_cond",
        "intake_type", "outcome_date", "outcome_type"],
    "pawdividend_louisville_intake_outcome.csv": [
        "animalid", "intype", "indate", "outtype", "outdate", "animaltype", "sex", "breed"],
}

RAW = (
    {"key": "pawdividend_austin_intakes_2013_2025.csv", "src": "data/external/austin_animal_center/aac_intakes_2013_2025.csv",
     "sha256": "51c698410c2f8d45dc1e137d1349178c458064d05495f83fb4faa0d19f31a879",
     "licence": "Public domain (City of Austin Open Data, licenseId PUBLIC_DOMAIN)", "attribution": "City of Austin, Texas — data.austintexas.gov",
     "source": "https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm"},
    {"key": "pawdividend_austin_outcomes_2013_2025.csv", "src": "data/external/austin_animal_center/aac_outcomes_2013_2025.csv",
     "sha256": "6c4d797df937e0aa51e0857589f5b64fa1fae645f31e3a662e10d2ee644a6c6e",
     "licence": "Public domain (City of Austin Open Data, licenseId PUBLIC_DOMAIN)", "attribution": "City of Austin, Texas — data.austintexas.gov",
     "source": "https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-2/9t4d-g238"},
    {"key": "pawdividend_long_beach_intakes_outcomes.csv", "src": "data/external/long_beach_animal_shelter/long_beach_animal_shelter_intakes_outcomes.csv",
     "sha256": "64a151bb15d3ac28ef3f2b03441352174c4da2a7c01cafaeb809cc15a59d8726",
     "licence": "CC BY 4.0", "attribution": "City of Long Beach Animal Care Services (data.longbeach.gov)",
     "source": "https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/"},
    {"key": "pawdividend_louisville_intake_outcome.csv", "src": "data/external/louisville_animal_services/louisville_animal_services_intake_outcome.csv",
     "sha256": "08bf4519a188fc3c9e266b8ccd83029a2b4d77a8900d5806d3201cf640a3fad8",
     "licence": "PDDL 1.0 (Open Data Commons Public Domain Dedication and License)", "attribution": "Louisville Metro Government Open Data (attribution optional)",
     "source": "https://louisville-metro-opendata-lojic.hub.arcgis.com/datasets/LOJIC::louisville-metro-ky-animal-service-intake-and-outcome/about"},
    {"key": "pawdividend_karlan_list_AER_merged.dta", "src": "data/external/karlan_list_2007/AER merged.dta",
     "sha256": "7d13b9c4394c567a663c9eed27e1212204b65fe284f64edc772d7f61bdb330b5",
     "licence": "CC0 1.0 Universal", "attribution": "Karlan & List (2007), AER 97(5):1774–1793; Harvard Dataverse doi:10.7910/DVN/27853",
     "source": "https://doi.org/10.7910/DVN/27853"},
)
AGGREGATES = (
    "phase6b_release_candidate.json", "phase6b_ablation_and_temporal.json",
    "phase6b_planner_examples.json", "phase6a1_multi_shelter_validation.json",
    "phase6a1_dataset_inventory.json", "phase6a1_harmonization_audit.json",
    "adoption_experiments.json", "pawpularity_experiments.json", "causal_fundraising.json",
)
MODEL_SRC = "src/pawdividend/models/care_runway_release_v1.json"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_retrain(staged_parquet: Path) -> dict:
    """Retrain the release model from the staged snapshot and compare with Phase 6B metrics."""
    ms = _load("ms", ROOT / "scripts" / "54_phase6a1_multi_shelter_validation.py")
    rc = _load("rc", ROOT / "scripts" / "58_phase6b_release_candidate.py")
    df = pd.read_parquet(staged_parquet)
    fit = df[df["period"] == "fit"]
    ev = df[df["period"] == "eval"]
    X, y, sw = ms.build_training_arrays(fit, include_site=False, equal_shelter_weights=True)
    model = ms.fit_model(X, y, sw)
    expected = json.loads((ROOT / "artifacts" / "public" / "phase6b_release_candidate.json").read_text())
    diffs = {}
    for shelter in RELEASE_SHELTERS:
        sub = ev[ev["shelter"] == shelter]
        cif, survival = ms.cif_from_probs_vec(ms.predict_probs_weeks(model, sub, include_site=False))
        metrics = rc.evaluate_planning(sub, cif, survival)
        ref = expected["internal_chronological"][shelter]["models"]["release_candidate"]
        diffs[shelter] = {
            "brier_84_abs_diff": abs(metrics["adoption"]["day_84"]["brier"] - ref["adoption"]["day_84"]["brier"]),
            "auroc_84_abs_diff": abs(metrics["adoption"]["day_84"]["auroc"] - ref["adoption"]["day_84"]["auroc"]),
            "duration_mae_abs_diff": abs(metrics["care_duration_days"]["mean_abs_error"] - ref["care_duration_days"]["mean_abs_error"]),
        }
    worst = max(max(v.values()) for v in diffs.values())
    return {
        "episodes": int(len(df)), "fit_episodes": int(len(fit)), "eval_episodes": int(len(ev)),
        "max_abs_metric_difference": worst, "per_shelter_abs_diff": diffs,
        "reproduced_within_1e-6": bool(worst < 1e-6),
        "note": "Snapshot retrains the Phase 6B/6C release candidate (Austin + Long Beach + Louisville fit periods; equal shelter weights; frozen hyperparameters).",
    }


DATASET_DESCRIPTION = (
    "PawDividend (AI Fur Good) reproducible dataset snapshot v1.1.0 (sanitised raw columns: no pet names, addresses, coordinates or ZIP codes). Contains: "
    "(1) raw public-domain City of Austin Animal Center intake/outcome CSVs; "
    "(2) City of Long Beach Animal Care Services intakes/outcomes (CC BY 4.0); "
    "(3) Louisville Metro Animal Services intake/outcome records (PDDL 1.0); "
    "(4) Karlan & List (2007) AER merged donor experiment (CC0 1.0); "
    "(5) a harmonised three-shelter episode snapshot (derived only from those sources); "
    "(6) previously computed public aggregate evidence JSON; and "
    "(7) the shipped compact Care Runway model artifact (MIT). "
    "Mixed licences: the dataset-level licence is marked 'other' because each file retains its own "
    "licence — see DATASET_README.md and SOURCE_CHECKSUMS.json for per-file licence and attribution. "
    "NOT included: Sonoma County (Terms of Use, no explicit open licence) or Dallas (no licence field) raw "
    "records, and no PetFinder.my competition records, images, identifiers or restricted trained weights. "
    "The release model was trained only on Austin, Long Beach and Louisville records."
)

README = """# PawDividend care-runway public dataset (snapshot v1.1.0)

Built for the AI Fur Good competition notebook `pawdividend-competition-notebook`.
Every file is checksum-verified by the notebook against the SHA-256 values in
`SOURCE_CHECKSUMS.json` and embedded in the notebook.

## Contents and licences

| Path | Content | Licence | Attribution |
|---|---|---|---|
| `pawdividend_austin_intakes_2013_2025.csv` | Austin Animal Center intakes (173,812 rows) | Public domain (City of Austin Open Data, `PUBLIC_DOMAIN`) | City of Austin, Texas — data.austintexas.gov |
| `pawdividend_austin_outcomes_2013_2025.csv` | Austin Animal Center outcomes (173,775 rows) | Public domain | City of Austin, Texas |
| `pawdividend_long_beach_intakes_outcomes.csv` | Long Beach Animal Shelter intakes/outcomes (58,582 rows) | CC BY 4.0 | City of Long Beach Animal Care Services (data.longbeach.gov) |
| `pawdividend_louisville_intake_outcome.csv` | Louisville Metro Animal Services records (65,585 rows) | PDDL 1.0 | Louisville Metro Government Open Data (attribution optional) |
| `pawdividend_karlan_list_AER_merged.dta` | Karlan & List (2007) randomised charitable-giving experiment (50,083 donors) | CC0 1.0 | Karlan & List (2007), AER 97(5):1774–1793, doi:10.7910/DVN/27853 |
| `pawdividend_shelter_episodes_three_shelters.parquet` | Harmonised dog/cat shelter episodes for Austin, Long Beach and Louisville (fit + eval periods, 249,262 episodes) | Derived from the three sources above; same per-source licences | Derived work by the PawDividend project |
| `pawdividend_agg_*.json` | Previously computed public aggregate evidence (validation metrics, ablations, dataset inventory, harmonisation audit) | MIT / CC BY 4.0 project documentation | PawDividend project |
| `pawdividend_model_care_runway_release_v1.json` | Shipped compact Care Runway model artifact (336 KB; MIT) | MIT | PawDividend project |

## Privacy sanitisation (snapshot v1.1.0)

Only the raw columns required to reproduce the harmonised episode snapshot are redistributed.
Withheld from the Austin, Long Beach and Louisville raw CSVs:

- pet names (`name`, `animal_name`);
- location text and street addresses (`found_location`, `crossing`);
- exact coordinates (`latitude`, `longitude`, `geopoint`);
- ZIP / jurisdiction codes (`sourcezipcode`, `jurisdiction`);
- unused fields (colours, free-text reasons, kennel codes, record object ids, administrative flags).

Columns kept: Austin intakes `animal_id, datetime, intake_type, intake_condition, animal_type,
sex_upon_intake, age_upon_intake, breed`; Austin outcomes `animal_id, datetime, outcome_type`;
Long Beach `kennel_identity, animal_type, sex, dob, intake_date, intake_cond, intake_type,
outcome_date, outcome_type`; Louisville `animalid, intype, indate, outtype, outdate, animaltype,
sex, breed`. Row counts are unchanged.

The harmonised parquet already carries only salted-hash animal keys and intake-time features; it
is unchanged. The Karlan & List (2007) CC0 donor-experiment microdata is retained as published:
donor-level covariates only, no names, addresses, emails, phone numbers or other direct identifiers.

## What is intentionally excluded

- **Sonoma County** raw records: County Terms of Use, no explicit open redistribution licence. Used only as an external evaluation domain on the owner's machine; aggregate metrics only in `pawdividend_agg_phase6b_release_candidate.json` (labelled previously computed external evidence). Lawful local reproduction: download from https://data.sonomacounty.ca.gov/d/924a-vesw under its Terms of Use and run `scripts/59_phase6b_ablations_temporal.py` locally.
- **Dallas Animal Services** raw records: no licence field (City of Dallas Open Data Policy). Used only as an external evaluation domain; aggregate metrics only. Lawful local reproduction: download from https://www.dallasopendata.com/d/txcn-ne83 and run the local script.
- **PetFinder.my competition records, images, identifiers and derivative weights**: kept strictly within Kaggle's authorised competition access (`competition_sources`). Only aggregate counts already published in the project reports appear in the notebook; no restricted records are redistributed.

## Harmonisation notes

Harmonised by `scripts/53_phase6a1_harmonize_shelters.py` with SHA-256-verified raw files.
Common schema: `shelter, animal_key (salted SHA-256 prefix), intake_date, outcome_date, los_days,
event, animal_type, age_months, age_band, is_mixed_breed, neutered_at_intake, intake_type_h,
intake_condition_h, complete84, period`. Events: Adoption, Transfer/Other exit, Return_to_owner,
Euthanasia/Died, Censored. Protocol: Austin fit intakes < 2020 / eval 2021–2022 (2023–2025 excluded);
Long Beach fit < 2024 / eval 2024–2025; Louisville fit < 2025 / eval 2025–2026H1. Evaluation
cohorts require complete 84-day follow-up. No row-level Sonoma or Dallas records are present.

## Checksum verification

The notebook refuses any file whose SHA-256 does not match `SOURCE_CHECKSUMS.json` (and the
expected hashes embedded at build time). Rebuild locally with `scripts/64_phase6d_build_dataset.py`.
"""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=STAGE_DEFAULT)
    parser.add_argument("--kaggle-username", default="hmarquardt")
    parser.add_argument("--dataset-slug", default="pawdividend-care-runway-data")
    parser.add_argument("--dataset-title", default="PawDividend Care Runway public shelter dataset")
    parser.add_argument("--skip-retrain-check", action="store_true")
    args = parser.parse_args()
    started = time.time()
    stage = args.out
    if stage.exists():
        shutil.rmtree(stage)
    files: dict = {}

    for item in RAW:
        source = ROOT / item["src"]
        if not source.is_file():
            raise SystemExit(f"missing raw source: {item['src']}")
        digest = sha256_file(source)
        if digest != item["sha256"]:
            raise SystemExit(f"checksum mismatch for {item['src']}: {digest}")
        target = stage / item["key"]
        target.parent.mkdir(parents=True, exist_ok=True)
        keep = SANITIZE_COLUMNS.get(item["key"])
        if keep:
            raw = pd.read_csv(source, low_memory=False)
            missing = [c for c in keep if c not in raw.columns]
            if missing:
                raise SystemExit(f"sanitisation columns missing in {item['src']}: {missing}")
            removed = [c for c in raw.columns if c not in keep]
            raw[keep].to_csv(target, index=False)
            files[item["key"]] = {
                "bytes": target.stat().st_size, "sha256": sha256_file(target),
                "rows": int(len(raw)), "sanitized": True,
                "columns_kept": keep, "columns_removed": removed,
                "source_sha256_original": digest, "source_bytes_original": source.stat().st_size,
                "licence": item["licence"], "attribution": item["attribution"], "source": item["source"]}
        else:
            shutil.copy2(source, target)
            files[item["key"]] = {
                "bytes": target.stat().st_size, "sha256": digest, "sanitized": False,
                "note": "retained as published (CC0 1.0); donor-level covariates only, no direct identifiers",
                "licence": item["licence"], "attribution": item["attribution"], "source": item["source"]}

    full = pd.read_parquet(ROOT / "data" / "derived" / "phase6a1_harmonized_episodes.parquet")
    subset = full[full["shelter"].isin(RELEASE_SHELTERS)].copy()
    parquet_rel = "pawdividend_shelter_episodes_three_shelters.parquet"
    parquet_path = stage / parquet_rel
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    subset.to_parquet(parquet_path, index=False)
    files[parquet_rel] = {
        "bytes": parquet_path.stat().st_size, "sha256": sha256_file(parquet_path),
        "licence": "Derived only from Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) records",
        "attribution": "PawDividend harmonisation (scripts/53_phase6a1_harmonize_shelters.py)",
        "source": "Harmonised from the raw files in this dataset"}

    for name in AGGREGATES:
        source = ROOT / "artifacts" / "public" / name
        if not source.is_file():
            raise SystemExit(f"missing aggregate artifact: {name}")
        target = stage / ("pawdividend_agg_" + name)
        shutil.copy2(source, target)
        files["pawdividend_agg_" + name] = {
            "bytes": target.stat().st_size, "sha256": sha256_file(target),
            "licence": "MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records)",
            "source": f"artifacts/public/{name}"}

    model_source = ROOT / MODEL_SRC
    model_target = stage / ("pawdividend_model_" + model_source.name)
    shutil.copy2(model_source, model_target)
    files["pawdividend_model_" + model_source.name] = {
        "bytes": model_target.stat().st_size, "sha256": sha256_file(model_target),
        "licence": "MIT code; trained only on public domain / CC BY 4.0 / PDDL shelter data",
        "source": MODEL_SRC}

    now = datetime.now(timezone.utc).isoformat()
    checksums = {"snapshot_version": SNAPSHOT_VERSION, "generated_at_utc": now,
                 "note": "SHA-256 checksums for every file in this Kaggle dataset snapshot.", "files": files}
    (stage / "SOURCE_CHECKSUMS.json").write_text(json.dumps(checksums, indent=2) + "\n", encoding="utf-8")
    (stage / "DATASET_README.md").write_text(README.strip() + "\n", encoding="utf-8")
    metadata = {
        "title": args.dataset_title,
        "subtitle": "Public-domain and open-licence shelter data, harmonised for reproducible ML",
        "id": f"{args.kaggle_username}/{args.dataset_slug}",
        "licenses": [{"name": "other"}],
        "description": DATASET_DESCRIPTION,
        "keywords": ["animal welfare", "shelter", "tabular classification", "survival analysis"],
        "expectedUpdateFrequency": "never",
    }
    (stage / "dataset-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")

    retrain = None if args.skip_retrain_check else verify_retrain(parquet_path)
    manifest = {
        "phase": "6D",
        "generated_at_utc": now,
        "snapshot_version": SNAPSHOT_VERSION,
        "kaggle_dataset_id": metadata["id"],
        "local_staging_directory": (str(stage.relative_to(ROOT)) if stage.is_relative_to(ROOT) else str(stage)) + " (gitignored; rebuilt by scripts/64_phase6d_build_dataset.py)",
        "kaggle_dataset_licence_field": "other (mixed per-file licences documented in description and DATASET_README.md)",
        "files": files,
        "file_count": len(files),
        "total_bytes": sum(entry["bytes"] for entry in files.values()),
        "exclusions": [
            "Sonoma County raw records — County Terms of Use, no explicit open redistribution licence; aggregate external-evaluation metrics only",
            "Dallas Animal Services raw records — no licence field; aggregate external-evaluation metrics only",
            "PetFinder.my competition records, images, identifiers and restricted derivative weights — authorised Kaggle competition access only",
            "No row-level restricted data, no private GitHub credentials, no production API dependency"],
        "sanitization": {
            "version": SNAPSHOT_VERSION,
            "policy": "Raw CSVs redistributed as column subsets containing only fields required to reproduce the harmonised snapshot; pet names, location/street addresses, coordinates, ZIP codes and unused fields withheld.",
            "withheld_field_classes": ["pet names", "location and street address text", "exact coordinates", "ZIP / jurisdiction codes", "colours, free-text reasons, kennel codes, record ids, administrative flags"],
            "files_sanitized": sorted(k for k, v in files.items() if v.get("sanitized")),
            "harness": "scripts/69_phase6f_sanitization_audit.py",
        },
        "retrain_verification": retrain,
        "runtime_seconds": round(time.time() - started, 2),
    }
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"staged {len(files)} files ({manifest['total_bytes'] / 1e6:.1f} MB) -> {stage}")
    print("manifest ->", MANIFEST_OUT)
    if retrain:
        print("retrain verification:", {k: retrain[k] for k in ("episodes", "fit_episodes", "eval_episodes", "max_abs_metric_difference", "reproduced_within_1e-6")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
