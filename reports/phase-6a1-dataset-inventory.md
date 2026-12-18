# Phase 6A.1 — expanded shelter dataset inventory

**Status:** Phase 6A.1 dataset inventory for multi-shelter validation. Raw datasets are stored locally under gitignored `data/external/`; this document and `artifacts/public/phase6a1_dataset_inventory.json` contain aggregate metadata only. No PetFinder.my endpoints were called; no restricted data or model weights were published.

## 1. Acquired datasets

| Shelter | Source / access | Licence & redistribution | Raw rows | Dog/Cat rows | Date coverage (raw) | Harmonized episodes | Fit / eval |
|---|---|---|---:|---:|---|---:|---:|
| **Austin Animal Center** (prior, reused) | [City of Austin open data](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm), `data/external/austin_animal_center/` | **Public domain** (`PUBLIC_DOMAIN`); redistribution permitted | 173,812 intakes / 173,775 outcomes | 163,853 clean Dog+Cat episodes (full history) | 2013-10-01 → 2025-05-05 | 138,476 (intakes <2023 only) | 107,088 / 22,516 |
| **Sonoma County Animal Services** | Socrata `924a-vesw` ([dataset](https://data.sonomacounty.ca.gov/d/924a-vesw)) via `resource/924a-vesw.csv` | **County of Sonoma Terms of Use**; `license` field unset — **no explicit open redistribution licence**; local research use only, do not redistribute raw records | 34,966 | 31,984 | 2013-08-16 → 2026-12-17 | 31,984 | 22,337 / 5,942 |
| **Long Beach Animal Shelter** | Opendatasoft `animal-shelter-intakes-and-outcomes` ([dataset](https://data.longbeach.gov/explore/dataset/animal-shelter-intakes-and-outcomes/)) CSV export | **CC BY 4.0** (attribution: City of Long Beach Animal Care Services); redistribution with attribution | 58,582 | 46,245 | 2013-07-24 → 2026-12-17 | 46,245 | 32,632 / 9,362 |
| **Louisville Metro Animal Services** | ArcGIS FeatureServer `Animal_IO_Data` ([Hub dataset](https://louisville-metro-opendata-lojic.hub.arcgis.com/datasets/LOJIC::louisville-metro-ky-animal-service-intake-and-outcome/about)) | **PDDL** (Open Data Commons Public Domain Dedication and License) per Louisville terms page; share/adapt permitted, attribution optional | 65,585 | 64,541 | 2022-01-01 → 2026-11-14 | 64,541 | 40,651 / 19,711 |
| **Dallas Animal Services** | Socrata `txcn-ne83` FY2000–present, filtered `animal_type in (DOG,CAT)` and `year in FY2019–FY2026` ([dataset](https://www.dallasopendata.com/d/txcn-ne83)) | **No licence field**; City of Dallas Open Data Policy (public-data publication); attribution City of Dallas; **no explicit redistribution licence** — local research use only, do not redistribute raw records | 232,401 | 232,401 kept for DOG/CAT filter | 2018-10-01 → 2025-10-08 | 191,197 after dropping 41,204 intermediate FOSTER/TREATMENT outcome rows | 139,026 / 45,020 |

**Total harmonized episodes:** 472,443 (341,734 fit; 102,551 eval — complete-84-day evaluation cohorts only). Local source manifests with SHA-256: `data/external/<shelter>/SOURCE.json`; acquisition script `scripts/52_phase6a1_acquire_datasets.py`; harmonization script `scripts/53_phase6a1_harmonize_shelters.py`; aggregate audit `artifacts/public/phase6a1_harmonization_audit.json`.

## 2. Not acquired / excluded sources

| Source | Access result | Why not used |
|---|---|---|
| **Shelter Animals Count — animal-level data** | Public page; request page says dataset requests are **closed for the remainder of the year (check 2027)**; available for a fee for research/non-commercial use under a Data Use Agreement | Not open downloadable microdata; no spend/new account authorised |
| **Shelter Animals Count — dashboards** | Public | Aggregate only, not animal-level |
| **Malaysian / Southeast Asian public historical animal-level shelter microdata** | No dataset located (PawsitivID 635-dataset directory has **no Malaysia/Singapore** entries; Thailand/Indonesia/Philippines appear only in a cross-country owned/street/shelter population-estimate dataset) | Not available; no scraping of PetFinder.my |
| **Taiwan Animal Adoption** (data.gov.tw dataset 85903) | Public, Open Government Data License 1.0 | East Asia not Southeast Asia; active adoption-listing snapshot (posting/open/close dates), not historical intake/outcome with competing exits |
| **PetFinder.my Adoption Prediction archive** (local restricted) | Existing local restricted archive | Listing-level ordinal data, no dates/competing outcomes; local feasibility only (see Malaysian assessment) |

## 3. Harmonized schema and outcome mapping

Common episode columns (local parquet `data/derived/phase6a1_harmonized_episodes.parquet`; gitignored): `shelter`, `animal_key` (salted SHA-256 prefix), `intake_date`, `outcome_date`, `los_days`, `event`, `animal_type`, `age_months`, `age_band` (0-3m / 4-12m / 13-36m / 37-84m / >84m / Unknown), `is_mixed_breed`, `neutered_at_intake`, `intake_type_h` (Stray / Owner_Surrender / Other / Unknown), `intake_condition_h` (Normal / Injured / Sick_or_Medical / Other / Unknown), `complete84`, `period`.

Harmonized event categories: **Adoption**, **Transfer** (includes rescue/other placement where documented), **Return_to_Owner**, **Euthanasia_Died** (euthanasia/died/disposal/dead-on-arrival), **Other_Exit** (administrative/other exit), **Censored** (no outcome date or still in care at dataset cutoff). For modeling, causes are combined to 4 competing events: Adoption; Transfer/Other_Exit; Return_to_Owner; Euthanasia_Died.

Per-shelter mapping decisions:
- **Austin:** chronological episodes from `_construct_episodes`; existing protocol preserved: fit intakes <2020, eval 2021–2022, **2023–2025 excluded**; no 2020 used.
- **Sonoma:** outcome map Adoption; Transfer/Transport; RTO/RTOS; Euthanize/Died/Disposal; other → Other_Exit. Sex Neutered/Spayed → neutered; age from DOB when present; mixed if breed contains MIX.
- **Long Beach:** kennel_identity = stay key; outcome map Adoption (incl. Foster-to-adopt); Rescue/Transfer/Transport/Return-to-rescue/Homefirst/SNR/community cat/return-to-wild/TNR → Transfer; Return to Owner; Euthanasia/Died/Disposal; other → Other_Exit. **No breed field → mixed missing for all**; age from DOB.
- **Louisville:** each row as a stay; outcome map Adoption; Transfer/Transport; RTO; Euth/DIED/Disposal; Foster/SNR/TNR/RTF/Release/Lost/Found → Other_Exit. **No age field (100% missing); no condition field (all Unknown)**; sex codes N/S → neutered.
- **Dallas:** activity-based rows; outcome map Adoption; Returned to Owner; Transfer; Euthanized/DIED/Disposal/Dead-on-arrival → Euthanasia_Died; TNR/SNR/Lost Exp/Found Exp/Closed/Other/Missing → Other_Exit; **FOSTER and TREATMENT outcome rows dropped (41,204, non-terminal intermediate)**; missing outcome date → Censored; **no age or sex fields**. No exact duplicate rows; 482 repeated animal+intake pairs retained as separate activity rows (documented limitation).

## 4. Missingness and data-quality findings

| Shelter | Age missing | Mixed missing | Neutered missing | Condition missing/unknown | Notes |
|---|---:|---:|---:|---:|---|
| Austin | 0% | 0% | 0% | 0% | full harmonized features |
| Sonoma | **19.2%** | 0% | 0% | 0% (Unknown is a category) | DOB missing drives age missing |
| Long Beach | 3.5% | **100%** | 0% | 0% | no breed field |
| Louisville | **100%** | 0% | 0% | **100% Unknown** | no age/condition fields |
| Dallas | **100%** | 0% | **100%** | 0% | no age/sex fields; activity-based outcomes |

Other quality issues:
- **Different outcome definitions/policies:** transfer vs rescue vs foster, TNR/community-cat returns, administrative closures, lost/found outcomes; coarse mapping cannot remove all differences.
- **Right-censoring / missing outcomes at cutoff:** Sonoma 0.5%, Long Beach 0.4%, Louisville 17.8% (no outcome date), Dallas 0.4%; Austin right-censored at cutoff/re-intake. Evaluation requires **complete 84-day follow-up** (terminal event or follow-up ≥84 days).
- **Repeat animals:** repeated animal IDs in every shelter (e.g., Louisville 13,045 repeated rows; Dallas 61,560; Sonoma 3,634; Long Beach 2,158) → episode-level records; evaluation treats episodes as independent (limitation; no cluster bootstrap in multi-shelter pass).
- **Population/policy shifts:** base 84-day adoption rates differ materially across shelters (Austin ≈54%, Dallas ≈40%, Louisville ≈31%, Long Beach ≈30%, Sonoma ≈23%); cross-shelter pooled predictions without site effects miscalibrate. Austin's earlier fit period differs from 2021–22 evaluation.
- **Leakage controls:** only intake-time features; IDs/names/descriptions excluded; no post-intake fields; Austin 2023–25 untouched; evaluation windows not used for model selection; site calibration uses fit period only.
- **Dallas date typos** in source (e.g., years 2920/2030/2031) exist but the FY2019–FY2026 API filter excluded them (min 2018-10-01, max 2025-10-08 in the downloaded subset); 828 rows had missing outcome date.

## 5. Reproducibility

- Acquisition: `python scripts/52_phase6a1_acquire_datasets.py` → `data/external/<shelter>/` + `SOURCE.json` + `artifacts/public/phase6a1_acquisition_run.json`.
- Harmonization: `python scripts/53_phase6a1_harmonize_shelters.py` → local parquet + `artifacts/public/phase6a1_harmonization_audit.json`.
- Inventory: `python scripts/56_phase6a1_dataset_inventory.py` → `artifacts/public/phase6a1_dataset_inventory.json`.
- Raw files remain local and gitignored; only aggregate metadata/evidence is committed.
