# Aggregate Data Quality Report (Phase 0A)

**Generated:** 2026-12-17 · **Evidence type:** **Observed** from local validation scripts (`scripts/01_`–`05_`)  
**Privacy constraint:** Strictly aggregate metrics only; zero individual records, IDs, or free-text fields are included.

---

## 1. Competition Corpus Integrity & Storage Summary

| Dataset | Total Files | Total Size | Archives Found | Corrupt Images | Corrupt JSONs | Zero-Byte Files |
|---|---:|---:|---|---:|---:|---:|
| `petfinder-adoption-prediction` | 163,871 | 2.3102 GB | None (0) | 0 | 0 | 0 |
| `petfinder-pawpularity-score` | 9,923 | 0.9691 GB | None (0) | 0 | n/a | 0 |
| **Combined Competition Data** | **173,794** | **3.2794 GB** | **None (0)** | **0** | **0** | **0** |

- **Adoption Prediction completeness:** Confirming directly against local files, `petfinder-adoption-prediction/` is **not empty**. All `58,311` train images + `14,465` test images, `58,311` train metadata JSONs + `14,465` test metadata JSONs, and `14,442` train sentiment JSONs + `3,865` test sentiment JSONs parsed cleanly with `0` errors.
- **Lookup table redundancy:** The 9 lookup CSVs (`breed_labels.csv`/`BreedLabels.csv`/`PetFinder-BreedLabels.csv`, color labels, state labels) are exact byte-identical triplicates (`307` breeds, `7` colors, `15` states).

---

## 2. PetFinder Adoption Prediction — Quality Audit

### 2.1 Partitioning & Association Integrity
- **Tabular counts:** `train.csv` = `14,993` rows × `24` cols; `test.csv` = `3,972` rows × `23` cols; `sample_submission.csv` = `3,972` rows; `PetID` is 100% unique (`0` duplicates, `0` train-test `PetID` overlap).
- **`PhotoAmt` vs. disk files:** **100% exact match** (`14,993/14,993` train, `3,972/3,972` test). Zero orphaned image, metadata, or sentiment files.
- **Missing media coverage:** `341` train (`2.27%`) and `114` test (`2.87%`) records have `0` photos and `0` Vision metadata JSONs. `551` train (`3.68%`) and `107` test (`2.69%`) records lack sentiment JSONs (including `13` train and `1` test records with null `Description`, plus non-supported/unparsed languages).

### 2.2 Explicit & Implicit Missingness
- **Explicit nulls:** Only `Name` (`8.44%` train, `10.42%` test) and `Description` (`0.09%` train, `0.03%` test) have `NaN` values.
- **Implicit sentinel / unspecified codes (train):**
  - `Breed2 == 0`: `71.78%` (`74.70%` test); `Breed1 == 0`: `0.03%` (`5` rows).
  - `Color2 == 0`: `29.82%`; `Color3 == 0`: `70.73%`.
  - `"Not Sure" (code 3)` medical flags: `Vaccinated` `12.46%`, `Dewormed` `11.88%`, `Sterilized` `12.11%`.
  - `Age == 0` months: `1.19%` (`179` train rows; `0.96%` test); `Age > 84` months: `0.94%` (max `255` months).

### 2.3 Duplicates, Rescuer Clustering & Leakage Risks
- **Exact duplicate feature vectors (excluding `PetID` & target):** `9` in train, `1` in test.
- **Duplicate normalized `Description`:** `327` groups covering `1,298` train records (`8.66%`); `31` distinct descriptions shared across multiple train rescuers; `24` shared between train and test.
- **Exact SHA-256 duplicate images:** `1,468` duplicate groups (`1,662` excess files) in train; `187` groups (`211` excess files) in test; **`37` exact SHA-256 image overlaps between train and test**. `111` exact image hashes are shared across different `RescuerID`s in train.
- **Rescuer clustering:** `5,595` unique rescuers in train, `1,518` in test, **`0` train-test overlap**. Top 1% of train rescuers account for `25.54%` of listings; top 10% account for `54.27%` (Gini = `0.5593`). Within-rescuer target variance explained is `ANOVA R^2 = 0.3272` ($\text{ICC}(1) = 0.2833$) among rescuers with $\ge 5$ listings (`0.4359` for $\ge 2$).

### 2.4 PII & Restricted Field Scan (Aggregate Counts Only)
- `RescuerID`: `100%` 32-char lowercase hex hashes (links multiple listings per rescuer).
- `Description`: `46` train and `13` test URLs detected; `0` emails and `0` Malaysian phone numbers matched standard regexes in `Description`/`Name`, though `3` train and `3` test `Name` values contain `@handles`, and `7.34%` of primary Vision metadata JSONs report `textAnnotations` (OCR/watermark risk). All raw text and images remain restricted.

---

## 3. PetFinder Pawpularity — Quality Audit

- **Tabular integrity:** `train.csv` = `9,912` rows × `14` cols (`0` nulls, `0` duplicate `Id`s). `test.csv` = `8` placeholder rows (`128×128` JPEGs, `0` nulls).
- **Duplicate tabular flag vectors:** `9,640` rows share identical 12-bit composition flag vectors (only `272` unique combinations across `9,912` rows).
- **Target anomalies:** `Pawpularity` (`1`–`100`) has mean `38.04`, median `33.0`, std `20.59`, and a noticeable boundary spike of **`288` rows (`2.91%`) at exact score `100`** (`241` rows `<= 5`).
- **Image dimensions & quality:** All `9,912` train images are valid RGB JPEGs (`0` EXIF tags, median `720×960` px, `67.3%` portrait).
- **Exact & near-duplicate images:** `0` exact SHA-256 duplicates in train or train-test; **`28` near-duplicate clusters (`56` images)** at `dhash <= 4` or `phash <= 4` (`max_cluster_size = 2`). Across the `27` `dhash <= 4` pairs, the absolute `Pawpularity` score discrepancy has **median `9.0` points**, mean `12.70`, max `37.0` — quantifying substantial label noise for nearly identical photos.

---

## 4. Cross-Dataset Linkage Quality

- **Identifier incompatibility:** Adoption `PetID` (9-char hex) vs. Pawpularity `Id` (32-char hex) share **`0` exact IDs**.
- **Image overlap discovery:** Across `72,776` Adoption images and `9,920` Pawpularity images, **`96` exact SHA-256 matches** and **`2,101` Pawpularity images (`21.18%`) within `dhash <= 4`** (`1,608` at `dhash == 0`; `2,099` matching Adoption primary `-1.jpg` photos) were detected.
- **Resolution domain shift:** Adoption primary images are heavily downscaled (median `399×400` px, `23.6 KB`) compared to Pawpularity train images (median `720×960` px, `91.8 KB`; height KS = `0.9268`, SMD = `-3.90`).

---

## 5. External Open Datasets — Quality Audit

### 5.1 Karlan & List (2007) (`AER merged.dta`)
- **Integrity:** `5,367,918` bytes (exact match to Harvard Dataverse `originalFileSize`), `50,083` rows × `51` columns.
- **Completeness & randomization balance:** Core experimental (`treatment`, `ratio`, `size`, `ask`, `gave`, `amount`) and donor-history (`freq`, `hpa`) fields have `0` nulls (`years` and `mrm2` have `1` null each). Zip-level census fields (`median_hhincome`, `pwhite`, `pblack`, etc.) have `~3.7%–4.1%` nulls. Pre-treatment covariate balance between treatment (`n=33,396`) and control (`n=16,687`) is tight ($|\text{SMD}| \le 0.0104$ across `freq`, `years`, `hpa`, `mrm2`, `median_hhincome`).

### 5.2 Austin Animal Center Historical Archive (2013–2025)
- **Integrity:** `173,812` intake rows (`156,287` unique `animal_id`s; `2013-10-01` to `2025-05-04`) and `173,775` outcome rows (`156,237` unique `animal_id`s; `2013-10-01` to `2025-05-05`), verified against SODA `count(*)`.
- **Linkage & repeat stays:** `155,423` `animal_id`s appear in both tables (`864` intakes-only; `814` outcomes-only); `13,487` animals have repeat intakes and `13,507` have repeat outcomes, requiring chronological intake-outcome episode pairing in Phase 0B.
- **Missingness:** `name` is null in `28.76%` of intakes (`49,991`) and `28.65%` of outcomes (`49,784`); `outcome_subtype` is null in `54.16%` (`94,115`); `outcome_type` has `46` nulls (`0.03%`).
