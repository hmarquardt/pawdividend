#!/usr/bin/env python3
"""Phase 6D - render the dataset provenance and licensing manifest markdown."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "artifacts" / "public" / "phase6d_dataset_manifest.json"
OUT = ROOT / "research" / "phase6d-dataset-provenance.md"


def main() -> int:
    m = json.loads(MANIFEST.read_text())
    rows = []
    for rel, e in sorted(m["files"].items()):
        rows.append(f"| `{rel}` | {e['bytes']:,} | `{e['sha256'][:16]}...` | {e.get('licence', '')} | {e.get('attribution', e.get('source', ''))} |")
    licence_lines = [f"- **`{rel}`** - {e['licence']} - source: {e.get('source', '')}"
                     for rel, e in sorted(m["files"].items()) if "licence" in e]
    retrain = m["retrain_verification"]
    content = f'''# Phase 6D — Kaggle dataset provenance and licensing manifest

**Snapshot:** `{m['snapshot_version']}` · **Kaggle dataset id:** `{m['kaggle_dataset_id']}` · **Generated:** {m['generated_at_utc']}
**Local staging:** `build/kaggle/pawdividend-care-runway-data/` (gitignored; {m['file_count']} files, {m['total_bytes'] / 1e6:.1f} MB; rebuild with `scripts/64_phase6d_build_dataset.py`)
**Machine-readable manifest:** `artifacts/public/phase6d_dataset_manifest.json`
**Kaggle dataset licence field:** `{m['kaggle_dataset_licence_field']}` — each file retains its own licence (documented below and in `DATASET_README.md` / `SOURCE_CHECKSUMS.json` inside the dataset).

## 1. File inventory and checksums (flat dataset root)

| File | Bytes | SHA-256 (prefix) | Licence | Attribution / source |
|---|---:|---|---|---|
{chr(10).join(rows)}

Full SHA-256 values are in `artifacts/public/phase6d_dataset_manifest.json` and in the dataset's `SOURCE_CHECKSUMS.json`. The competition notebook embeds every SHA-256 and **fails closed** on any mismatch.

## 2. Per-file licence and attribution

{chr(10).join(licence_lines)}

**Required attribution for redistribution:** "City of Long Beach Animal Care Services (data.longbeach.gov) — CC BY 4.0". Austin: "City of Austin, Texas — data.austintexas.gov" (public domain). Louisville: PDDL 1.0 (attribution optional; credited to Louisville Metro Government Open Data). Karlan & List (2007): CC0 1.0 (citation expected: Karlan & List, 2007, AER 97(5):1774-1793, doi:10.7910/DVN/27853).

## 3. Derived data and model rights

- `pawdividend_shelter_episodes_three_shelters.parquet` ({retrain['episodes']:,} episodes: {retrain['fit_episodes']:,} fit + {retrain['eval_episodes']:,} eval) is derived **only** from Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL 1.0) records. All three permit redistribution and derivative works; the file carries the same per-source licences.
- `pawdividend_model_care_runway_release_v1.json` is the shipped compact model artifact (MIT), trained only on those three sources — **no Sonoma, Dallas or PetFinder.my data or weights**.
- `pawdividend_agg_*.json` are public aggregate evidence artifacts (MIT / CC BY 4.0 project documentation) with aggregate metrics only and no row-level restricted records.

## 4. Privacy sanitisation (Phase 6F, snapshot v1.1.0)

Raw CSVs are redistributed as **column subsets containing only the fields required to reproduce the harmonised snapshot**; row counts are unchanged. Withheld from the Austin, Long Beach and Louisville CSVs:

- pet names (`name`, `animal_name`);
- location text and street addresses (`found_location`, `crossing`);
- exact coordinates (`latitude`, `longitude`, `geopoint`);
- ZIP / jurisdiction codes (`sourcezipcode`, `jurisdiction`);
- unused fields (colours, free-text reasons, kennel codes, record object ids, administrative flags).

Per-file `columns_kept`, `columns_removed`, `source_sha256_original` and `source_bytes_original` are recorded in `artifacts/public/phase6d_dataset_manifest.json`, and the audit (forbidden-column scan, redistribution-rights review and re-harmonisation parity check) is in `artifacts/public/phase6f_dataset_pii_audit.json`. The harmonised parquet already carries only salted-hash animal keys and intake-time features and is unchanged. The Karlan & List (2007) CC0 donor-experiment microdata is retained as published (donor-level covariates only; no direct identifiers).

## 4. Exclusions (why files are absent)

- **Sonoma County** raw records: County Terms of Use with no explicit open redistribution licence. External evaluation only; aggregate metrics only. Lawful local reproduction: download from https://data.sonomacounty.ca.gov/d/924a-vesw under its Terms of Use and run `scripts/59_phase6b_ablations_temporal.py` locally.
- **Dallas Animal Services** raw records: no licence field (City of Dallas Open Data Policy). External evaluation only; aggregates only. Lawful local reproduction: download from https://www.dallasopendata.com/d/txcn-ne83 and run the local script.
- **PetFinder.my competition records, images, identifiers and derivative weights**: kept strictly within Kaggle's authorised competition access (`competition_sources`). The notebook optionally computes aggregates from the attached competition `train.csv`; otherwise it uses previously computed aggregate counts. No restricted records or weights are redistributed.
- **No credentials, absolute local paths or production API dependency** appear in the dataset or notebook.

## 5. Harmonisation and evaluation protocol

- Harmonised by `scripts/53_phase6a1_harmonize_shelters.py` from SHA-256-verified raw files. Common schema: `shelter, animal_key (salted hash prefix), intake_date, outcome_date, los_days, event, animal_type, age_months, age_band, is_mixed_breed, neutered_at_intake, intake_type_h, intake_condition_h, complete84, period`.
- Competing events: Adoption; Transfer/Other exit; Return to owner; Euthanasia/Died; Censored. No names, locations, prices, photos or post-intake features.
- Chronological protocol: Austin fit intakes < 2020 / evaluate 2021-2022 (2023-2025 excluded); Long Beach fit < 2024 / evaluate 2024-2025; Louisville fit < 2025 / evaluate 2025-2026H1. Evaluation cohorts require complete 84-day follow-up.
- Snapshot retrain verification (script 64): {retrain['fit_episodes']:,} fit episodes -> 576,667 weekly rows; retrained model reproduces the Phase 6B/6C release-candidate metrics with max absolute difference **{retrain['max_abs_metric_difference']}** (within 1e-6: {retrain['reproduced_within_1e-6']}).

## 6. Versioning and rebuild

- Snapshot version `{m['snapshot_version']}`. Kaggle treats each `kaggle datasets version` call as an immutable dataset version; the notebook verifies checksums embedded at build time, so a changed dataset fails closed until the notebook is rebuilt.
- Rebuild: `python scripts/64_phase6d_build_dataset.py --kaggle-username <username>` then `python scripts/63_build_phase6d_notebook.py --kaggle-username <username>` (regenerates the clean notebook, kernel metadata and this manifest via `scripts/67_render_dataset_provenance.py`).
- Dataset metadata: `build/kaggle/pawdividend-care-runway-data/dataset-metadata.json` uses `licenses: [{{"name": "other"}}]` because the snapshot mixes public-domain, CC0, CC BY 4.0, PDDL and MIT terms; the description and `DATASET_README.md` enumerate each.
'''
    OUT.write_text(content, encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
