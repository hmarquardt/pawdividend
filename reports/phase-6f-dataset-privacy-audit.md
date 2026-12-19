# Phase 6F — Kaggle dataset privacy audit and sanitisation (snapshot v1.1.0)

**Date:** 2026-12-18 · **Scope:** the prepared Kaggle dataset `hmarquardt/pawdividend-care-runway-data-release` and its redistribution rights. **No repository, dataset or notebook visibility was changed; no competition submission; no application or model change.**

## 1. What was audited

The Phase 6D snapshot (`v1.0.0`) contained 16 files: four raw shelter CSVs (Austin intakes/outcomes, Long Beach, Louisville), the Karlan & List (2007) donor-experiment microdata, the harmonised three-shelter parquet, nine aggregate evidence JSONs and the shipped compact model artifact. Every file was inspected column-by-column together with its source licence.

### 1.1 Unnecessary personal information found in v1.0.0

| File | Field(s) | Why unnecessary |
|---|---|---|
| Austin intakes | `name` (pet name), `found_location` (free-text location, often a street address or intersection), `datetime2`, `color` | Not used to train or validate any model; addresses are the most sensitive field in the file |
| Austin outcomes | `name` (pet name), `date_of_birth`, `monthyear`, `outcome_subtype`, `animal_type`, `sex_upon_outcome`, `age_upon_outcome`, `breed`, `color` | Harmonisation reads only `animal_id`, `datetime`, `outcome_type` |
| Long Beach | `animal_name` (pet name), `crossing` (**street address text**, e.g. "100 BLK BAY SHORE"), `latitude`, `longitude`, `geopoint` (**exact GPS coordinates**), `jurisdiction`, `animal_id`, colours, `reason`, `intake_subtype`, `outcome_subtype`, death/alive/current flags, `intake_duration` | Harmonisation reads only `kennel_identity`, `animal_type`, `sex`, `dob`, `intake_date`, `intake_cond`, `intake_type`, `outcome_date`, `outcome_type` |
| Louisville | `sourcezipcode` (**ZIP/postal code**), `jurisdiction` (ZIP codes), `kennel`, `insubtype`, `surreason`, `outsubtype`, `bites`, `petsize`, `color`, `ObjectId` (record id) | Harmonisation reads only `animalid`, `intype`, `indate`, `outtype`, `outdate`, `animaltype`, `sex`, `breed` |
| Karlan & List (CC0) | 51 donor-level covariates (`treatment`, `amount`, `gave`, `state50one`, `statecnt`, `pwhite`, `median_hhincome`, …) | **Retained unchanged**: CC0 1.0 as published; donor-level covariates only — **no names, addresses, emails, phones or other direct identifiers** (scan: `direct_identifier_columns: []`). Required for the donor-matching experiment |
| Aggregate JSONs (9 files) | — | Scanned recursively for row-level keys (`animal_key`, `petid`, `rescuerid`, `donor_id`, `animal_id`, `record_id`): **none found** |
| Harmonised parquet | `animal_key` only (salted SHA-256 prefix), intake-time features | Already carries no names, addresses, coordinates or ZIPs; **unchanged** |
| Model artifact | Tree structure, features, thresholds | No personal data |

Although Austin, Long Beach and Louisville are public open datasets, redistributing pet names, street addresses, GPS coordinates and ZIP codes is unnecessary for reproducing the research. Those fields are therefore withheld.

## 2. Sanitisation performed (snapshot v1.1.0)

`scripts/64_phase6d_build_dataset.py` now writes each raw CSV as a **column subset** (row counts unchanged) and records `columns_kept`, `columns_removed`, `source_sha256_original` and `source_bytes_original` in `artifacts/public/phase6d_dataset_manifest.json`.

| Snapshot file | Rows | Columns kept | Columns withheld |
|---|---:|---|---|
| `pawdividend_austin_intakes_2013_2025.csv` | 173,812 | `animal_id, datetime, intake_type, intake_condition, animal_type, sex_upon_intake, age_upon_intake, breed` | `name`, `datetime2`, `found_location`, `color` |
| `pawdividend_austin_outcomes_2013_2025.csv` | 173,775 | `animal_id, datetime, outcome_type` | `date_of_birth`, `name`, `monthyear`, `outcome_subtype`, `animal_type`, `sex_upon_outcome`, `age_upon_outcome`, `breed`, `color` |
| `pawdividend_long_beach_intakes_outcomes.csv` | 58,582 | `kennel_identity, animal_type, sex, dob, intake_date, intake_cond, intake_type, outcome_date, outcome_type` | `animal_id`, `animal_name`, `primary_color`, `secondary_color`, `intake_subtype`, `reason`, `crossing`, `jurisdiction`, `outcome_subtype`, `latitude`, `longitude`, `intake_is_dead`, `geopoint`, `intake_duration`, `is_current_month`, `outcome_is_dead`, `outcome_is_current`, `outcome_is_other`, `outcome_is_alive`, `was_outcome_alive` |
| `pawdividend_louisville_intake_outcome.csv` | 65,585 | `animalid, intype, indate, outtype, outdate, animaltype, sex, breed` | `kennel`, `jurisdiction`, `insubtype`, `surreason`, `outsubtype`, `bites`, `petsize`, `color`, `sourcezipcode`, `ObjectId` |

Snapshot size: **98.0 MB → 47.7 MB**; 16 files unchanged; `pawdividend_shelter_episodes_three_shelters.parquet` (249,262 rows), the model artifact and all aggregate artifacts are byte-identical to v1.0.0. `scripts/53_phase6a1_harmonize_shelters.py` gained one tolerance line (missing `name` column → empty string; the value is not used downstream) so the sanitised CSVs can regenerate the parquet directly.

## 3. Redistribution rights, attribution and licensing (confirmed)

| Source (files in snapshot) | Licence | Redistribution | Attribution requirement |
|---|---|---|---|
| City of Austin Animal Center — `pawdividend_austin_intakes_2013_2025.csv`, `pawdividend_austin_outcomes_2013_2025.csv` (sanitised columns) | **Public domain** (`licenseId: PUBLIC_DOMAIN`, data.austintexas.gov) | Permitted | City of Austin, Texas — data.austintexas.gov (courtesy) |
| City of Long Beach Animal Care Services — `pawdividend_long_beach_intakes_outcomes.csv` (sanitised columns) | **CC BY 4.0** | Permitted with attribution | **Required:** “City of Long Beach Animal Care Services (data.longbeach.gov) — CC BY 4.0” |
| Louisville Metro Animal Services — `pawdividend_louisville_intake_outcome.csv` (sanitised columns) | **PDDL 1.0** | Permitted | Optional — credited to Louisville Metro Government Open Data |
| Karlan & List (2007) — `pawdividend_karlan_list_AER_merged.dta` | **CC0 1.0** (Harvard Dataverse doi:10.7910/DVN/27853) | Permitted | Citation expected: Karlan & List (2007), AER 97(5):1774–1793 |
| PawDividend harmonised parquet, aggregate JSONs, model artifact | **MIT** / project **CC BY 4.0** documentation | Permitted | PawDividend / Elastic Banana |

The attribution text is present in the dataset's `DATASET_README.md`, in `SOURCE_CHECKSUMS.json` and in the notebook appendix. Kaggle dataset-level licence remains `other` (mixed per-file licences documented). **Excluded as before:** Sonoma County and Dallas raw records (no explicit redistribution licence — aggregate evidence only), and all PetFinder.my competition records, images, identifiers and restricted weights.

## 4. Verification

`scripts/69_phase6f_sanitization_audit.py --reharmonize` → `artifacts/public/phase6f_dataset_pii_audit.json`: **6/6 checks passed**

| Check | Result |
|---|---|
| No forbidden columns in raw CSVs (`name`, `animal_name`, `found_location`, `crossing`, `latitude`, `longitude`, `geopoint`, `sourcezipcode`, `jurisdiction`, `kennel`, `ObjectId`, `date_of_birth`, `email`, `phone`, `address`) | **Pass** |
| Required harmonisation columns present in all four CSVs | **Pass** |
| Row counts unchanged (173,812 / 173,775 / 58,582 / 65,585) | **Pass** |
| Karlan & List: no direct-identifier columns | **Pass** |
| Aggregate JSONs: no row-level keys in 9 files | **Pass** |
| Re-harmonisation from the sanitised CSVs reproduces the snapshot parquet exactly | **Pass** — 249,262 rows identical (`austin` 138,476 · `long_beach` 46,245 · `louisville` 64,541) |

Snapshot retrain verification after rebuild (`scripts/64`): 180,371 fit episodes → retrained model reproduces the Phase 6B/6C release-candidate metrics with **max absolute difference 0.0** (`reproduced_within_1e-6: true`).

## 5. Kaggle re-publication and notebook reproducibility re-verification

| Step | Result |
|---|---|
| Kaggle dataset new version | `kaggle datasets version` pushed snapshot **v1.1.0** (private; licence field `other`; files show the sanitised column subsets, e.g. Austin intakes 16.1 MB vs 32.3 MB before) |
| Notebook rebuilt | `scripts/63_build_phase6d_notebook.py` embeds the new SHA-256 map (v1.1.0) — 36 cells, 8 figures |
| Local clean-kernel execution | **8/8** evidence checks; 0 cell errors; 8 figures; `snapshot verified: 16 files \| 47.7 MB`; adoption Brier 84 d **0.1735**, AUROC **0.8154**, duration MAE **16.8867 d**; retrained artifact vs deployed model max abs probability difference **0.0** |
| Kaggle execution | Notebook **version 2 COMPLETE** (private, CPU, internet off, accelerator none; kernel id_no `153167504`): **60.9 s** wall-clock, **694.9 MB** peak RSS, **8 figures**, **0 errors**, 16/16 checksums verified; adoption Brier 84 d **0.1735**, AUROC **0.8154**, duration MAE **16.8867 d**; max discrepancy vs recorded Phase 6B **0.0**; retrained compact model vs deployed Phase 6C artifact **0.0**; pure-Python vs LightGBM **2.67e-08**; planner **5/5**; **12/12** evidence checks (`artifacts/public/phase6d_kaggle_execution.json`) |

## 6. Outcome

Sanitisation was necessary and has been completed. The published snapshot now carries only the columns needed to reproduce the harmonised dataset and the research; the notebook fails closed on any checksum mismatch and reproduces identical metrics and an identical model on Kaggle.

**Re-verification outcome (2026-12-18):** the sanitised snapshot v1.1.0 was uploaded as a new Kaggle dataset version (status `ready`), the notebook was rebuilt with the new 16-file SHA-256 map and executed on Kaggle as version 2 — **COMPLETE, 12/12 evidence checks, metrics and model identical to the deployed Phase 6C artifact**.
