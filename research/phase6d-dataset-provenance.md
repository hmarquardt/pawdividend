# Phase 6D — Kaggle dataset provenance and licensing manifest

**Snapshot:** `v1.1.0` · **Kaggle dataset id:** `hmarquardt/pawdividend-care-runway-data-release` · **Generated:** 2026-12-19T00:03:29.004815+00:00
**Local staging:** `build/kaggle/pawdividend-care-runway-data/` (gitignored; 16 files, 47.7 MB; rebuild with `scripts/64_phase6d_build_dataset.py`)
**Machine-readable manifest:** `artifacts/public/phase6d_dataset_manifest.json`
**Kaggle dataset licence field:** `other (mixed per-file licences documented in description and DATASET_README.md)` — each file retains its own licence (documented below and in `DATASET_README.md` / `SOURCE_CHECKSUMS.json` inside the dataset).

## 1. File inventory and checksums (flat dataset root)

| File | Bytes | SHA-256 (prefix) | Licence | Attribution / source |
|---|---:|---|---|---|
| `pawdividend_agg_adoption_experiments.json` | 35,185 | `5d9d94ec87e58e43...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/adoption_experiments.json |
| `pawdividend_agg_causal_fundraising.json` | 23,329 | `7e6655b2f1209584...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/causal_fundraising.json |
| `pawdividend_agg_pawpularity_experiments.json` | 12,597 | `83b050bbb7218b77...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/pawpularity_experiments.json |
| `pawdividend_agg_phase6a1_dataset_inventory.json` | 23,950 | `5f5dbcb2d54fd29d...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/phase6a1_dataset_inventory.json |
| `pawdividend_agg_phase6a1_harmonization_audit.json` | 6,373 | `1d013593fe9abe8f...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/phase6a1_harmonization_audit.json |
| `pawdividend_agg_phase6a1_multi_shelter_validation.json` | 103,292 | `a52a38c1b7b9338a...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/phase6a1_multi_shelter_validation.json |
| `pawdividend_agg_phase6b_ablation_and_temporal.json` | 25,591 | `9eb20ca3f7dd72e4...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/phase6b_ablation_and_temporal.json |
| `pawdividend_agg_phase6b_planner_examples.json` | 5,311 | `5542fa3309e9f3f0...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/phase6b_planner_examples.json |
| `pawdividend_agg_phase6b_release_candidate.json` | 66,729 | `914dca36f2bde6a4...` | MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) | artifacts/public/phase6b_release_candidate.json |
| `pawdividend_austin_intakes_2013_2025.csv` | 16,082,766 | `38b3e0ca8046a5c1...` | Public domain (City of Austin Open Data, licenseId PUBLIC_DOMAIN) | City of Austin, Texas — data.austintexas.gov |
| `pawdividend_austin_outcomes_2013_2025.csv` | 6,646,789 | `556e6f1be06cafc8...` | Public domain (City of Austin Open Data, licenseId PUBLIC_DOMAIN) | City of Austin, Texas — data.austintexas.gov |
| `pawdividend_karlan_list_AER_merged.dta` | 5,367,918 | `7d13b9c4394c567a...` | CC0 1.0 Universal | Karlan & List (2007), AER 97(5):1774–1793; Harvard Dataverse doi:10.7910/DVN/27853 |
| `pawdividend_long_beach_intakes_outcomes.csv` | 4,658,878 | `0e544445c4bd2624...` | CC BY 4.0 | City of Long Beach Animal Care Services (data.longbeach.gov) |
| `pawdividend_louisville_intake_outcome.csv` | 4,974,318 | `cbc968b27411875a...` | PDDL 1.0 (Open Data Commons Public Domain Dedication and License) | Louisville Metro Government Open Data (attribution optional) |
| `pawdividend_model_care_runway_release_v1.json` | 335,747 | `d3bb045c0402031d...` | MIT code; trained only on public domain / CC BY 4.0 / PDDL shelter data | src/pawdividend/models/care_runway_release_v1.json |
| `pawdividend_shelter_episodes_three_shelters.parquet` | 9,379,333 | `0859fd5559c06de3...` | Derived only from Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) records | PawDividend harmonisation (scripts/53_phase6a1_harmonize_shelters.py) |

Full SHA-256 values are in `artifacts/public/phase6d_dataset_manifest.json` and in the dataset's `SOURCE_CHECKSUMS.json`. The competition notebook embeds every SHA-256 and **fails closed** on any mismatch.

## 2. Per-file licence and attribution

- **`pawdividend_agg_adoption_experiments.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/adoption_experiments.json
- **`pawdividend_agg_causal_fundraising.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/causal_fundraising.json
- **`pawdividend_agg_pawpularity_experiments.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/pawpularity_experiments.json
- **`pawdividend_agg_phase6a1_dataset_inventory.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/phase6a1_dataset_inventory.json
- **`pawdividend_agg_phase6a1_harmonization_audit.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/phase6a1_harmonization_audit.json
- **`pawdividend_agg_phase6a1_multi_shelter_validation.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/phase6a1_multi_shelter_validation.json
- **`pawdividend_agg_phase6b_ablation_and_temporal.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/phase6b_ablation_and_temporal.json
- **`pawdividend_agg_phase6b_planner_examples.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/phase6b_planner_examples.json
- **`pawdividend_agg_phase6b_release_candidate.json`** - MIT / CC BY 4.0 project aggregate evidence (no row-level restricted records) - source: artifacts/public/phase6b_release_candidate.json
- **`pawdividend_austin_intakes_2013_2025.csv`** - Public domain (City of Austin Open Data, licenseId PUBLIC_DOMAIN) - source: https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm
- **`pawdividend_austin_outcomes_2013_2025.csv`** - Public domain (City of Austin Open Data, licenseId PUBLIC_DOMAIN) - source: https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-2/9t4d-g238
- **`pawdividend_karlan_list_AER_merged.dta`** - CC0 1.0 Universal - source: https://doi.org/10.7910/DVN/27853
- **`pawdividend_long_beach_intakes_outcomes.csv`** - CC BY 4.0 - source: https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/
- **`pawdividend_louisville_intake_outcome.csv`** - PDDL 1.0 (Open Data Commons Public Domain Dedication and License) - source: https://louisville-metro-opendata-lojic.hub.arcgis.com/datasets/LOJIC::louisville-metro-ky-animal-service-intake-and-outcome/about
- **`pawdividend_model_care_runway_release_v1.json`** - MIT code; trained only on public domain / CC BY 4.0 / PDDL shelter data - source: src/pawdividend/models/care_runway_release_v1.json
- **`pawdividend_shelter_episodes_three_shelters.parquet`** - Derived only from Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) records - source: Harmonised from the raw files in this dataset

**Required attribution for redistribution:** "City of Long Beach Animal Care Services (data.longbeach.gov) — CC BY 4.0". Austin: "City of Austin, Texas — data.austintexas.gov" (public domain). Louisville: PDDL 1.0 (attribution optional; credited to Louisville Metro Government Open Data). Karlan & List (2007): CC0 1.0 (citation expected: Karlan & List, 2007, AER 97(5):1774-1793, doi:10.7910/DVN/27853).

## 3. Derived data and model rights

- `pawdividend_shelter_episodes_three_shelters.parquet` (249,262 episodes: 180,371 fit + 51,589 eval) is derived **only** from Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL 1.0) records. All three permit redistribution and derivative works; the file carries the same per-source licences.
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
- Snapshot retrain verification (script 64): 180,371 fit episodes -> 576,667 weekly rows; retrained model reproduces the Phase 6B/6C release-candidate metrics with max absolute difference **0.0** (within 1e-6: True).

## 6. Versioning and rebuild

- Snapshot version `v1.1.0`. Kaggle treats each `kaggle datasets version` call as an immutable dataset version; the notebook verifies checksums embedded at build time, so a changed dataset fails closed until the notebook is rebuilt.
- Rebuild: `python scripts/64_phase6d_build_dataset.py --kaggle-username <username>` then `python scripts/63_build_phase6d_notebook.py --kaggle-username <username>` (regenerates the clean notebook, kernel metadata and this manifest via `scripts/67_render_dataset_provenance.py`).
- Dataset metadata: `build/kaggle/pawdividend-care-runway-data/dataset-metadata.json` uses `licenses: [{"name": "other"}]` because the snapshot mixes public-domain, CC0, CC BY 4.0, PDDL and MIT terms; the description and `DATASET_README.md` enumerate each.
