# AI Fur Good — Phase 0A Research Findings

**Date:** 2026-12-17 · **Phase Gate:** 0A (Research Foundation & Data Discovery)  
**Hardware:** Apple Silicon M2 MacBook Air (`arm64`, 8 logical cores, 16 GB RAM, 103.7 GB free disk)  
**Decision posture:** Research-first checkpoint. No application architecture or product mechanism has been committed.

---

## 1. Executive Summary

All six Phase 0A workstreams are complete and verified via automated tests:

1. **Reproducible Python 3.12 environment initialized** locally (`uv.lock`, `pyproject.toml`, Homebrew `libomp`, `lightgbm 4.7.0`, local-only Git with zero remotes, strict `.gitignore`).
2. **Competition corpus verified intact (not empty):** `173,794` files (`3.2794 GB`) across `petfinder-adoption-prediction` (`163,871` files, `2.31 GB`) and `petfinder-pawpularity-score` (`9,923` files, `0.97 GB`), with `0` corrupt images or JSON files and `100%` `PhotoAmt`-to-file alignment.
3. **Critical modeling & leakage constraints uncovered:**
   - **Adoption Prediction:** `RescuerID` exhibits `0` train/test overlap, high concentration (`Gini = 0.5593`), and explains `ANOVA R^2 = 0.3272` of `AdoptionSpeed` variance (`>=5` listings). Naive random splits leak severely; 5-fold `StratifiedGroupKFold` by `RescuerID` is implemented and verified (`0` fold overlap).
   - **Pawpularity:** The 12 tabular photo-composition flags alone have **essentially zero predictive signal** (`5-fold Ridge OOF RMSE = 20.5901` vs. constant-mean `20.5910`, $R^2 = 0.000083$). Visual pixel/embedding features are mandatory for H2, guarded by near-duplicate cluster grouping (`28` clusters; `9.0`-point median score disagreement across near-identical images).
   - **Cross-dataset discovery:** While `PetID` (`9-hex`) and `Id` (`32-hex`) share **`0` IDs**, perceptual hashing across all `72,776 × 9,920` images uncovered **`96` exact SHA-256 matches and `2,101` Pawpularity images (`21.2%`) matching Adoption photos (`dhash <= 4`)**, alongside a steep resolution domain shift (median `400 px` vs. `960 px`, height KS = `0.9268`).
4. **Authorized open-license external datasets acquired & replicated:**
   - **Karlan & List (2007)** (`CC0 1.0`, `n=50,083` prior donors): Replicated exact control vs. `1:1` / `2:1` / `3:1` arm estimates (`$0.132`, `$0.104`, `$0.044` uncapped incremental donor USD per sponsor dollar) with 95% CIs and covariate balance checks.
   - **Austin Animal Center (2013–2025)** (`Public Domain`, `173,812` intakes / `173,775` outcomes, `155,423` shared `animal_id`s): Acquired via paginated SODA API for Phase 0B continuous-time survival cross-checking.

---

## 2. Visual Diagnostics Summary (Aggregate-Only)

Generated reproducibly from `artifacts/public/*.json` via [phase_0a_eda.ipynb](file:///Users/hmarquardt/aifurgood/notebooks/phase_0a_eda.ipynb):

- [adoption_speed_distribution.png](file:///Users/hmarquardt/aifurgood/artifacts/public/figures/adoption_speed_distribution.png) — `AdoptionSpeed` by species (`27.99%` right-censored `>100d`, Cats faster than Dogs: `54.9%` vs. `46.3%` within 30 days).
- [adoption_rescuer_concentration.png](file:///Users/hmarquardt/aifurgood/artifacts/public/figures/adoption_rescuer_concentration.png) — Top 10% of rescuers hold `54.3%` of listings; within-rescuer `ANOVA R^2 = 0.4359` (`>=2` listings) and `0.3272` (`>=5`).
- [adoption_key_features.png](file:///Users/hmarquardt/aifurgood/artifacts/public/figures/adoption_key_features.png) — Disparity drivers in Class 4 (`>100d`): `0` photos (`62.5%`), Age `13–36m` (`42.8%`) vs `1–3m` (`18.4%`), `Sterilized=Yes` (`41.6%` vs `No` `21.4%`, likely mutable-snapshot confounding).
- [pawpularity_distribution_and_flags.png](file:///Users/hmarquardt/aifurgood/artifacts/public/figures/pawpularity_distribution_and_flags.png) — Skewed score (`mean=38.04`, `median=33.0`, `2.91%` at `100`) and near-zero correlation across all 12 composition flags.
- [cross_dataset_image_shift.png](file:///Users/hmarquardt/aifurgood/artifacts/public/figures/cross_dataset_image_shift.png) — Resolution KS gap (`0.9268` height, `0.7889` file size) contrasted with `2,101` perceptual near-duplicate matches.
- [karlan_list_replication_summary.png](file:///Users/hmarquardt/aifurgood/artifacts/public/figures/karlan_list_replication_summary.png) — Direct-mail response lift (`1.79%` control vs `2.07%`–`2.27%` match arms) and diminishing returns above `1:1`.

---

## 3. Evidence Classification Ledger

| Claim / Artifact | Evidence Type | Source | Scope & Validity Caveat |
|---|---|---|---|
| Competition file counts, hashes, schema, `0` corrupt files | **Observed** | [data_inventory.json](file:///Users/hmarquardt/aifurgood/artifacts/public/data_inventory.json) | Exact full-corpus local measurement |
| `AdoptionSpeed` distributions, rescuer ICC, feature associations | **Observed** | [eda_adoption.json](file:///Users/hmarquardt/aifurgood/artifacts/public/eda_adoption.json) | Historical Malaysian PetFinder listings; interval/right-censored labels |
| `Pawpularity` 12-flag Ridge RMSE (`20.5901` vs `20.5910`) & near-dups | **Observed** | [eda_pawpularity.json](file:///Users/hmarquardt/aifurgood/artifacts/public/eda_pawpularity.json) | Proves 12 flags alone fail H2; pixel models untested until Phase 0B |
| `2,101` cross-dataset `dhash<=4` image matches & height KS=`0.9268` | **Observed** | [eda_cross_dataset.json](file:///Users/hmarquardt/aifurgood/artifacts/public/eda_cross_dataset.json) | Requires strict de-duplication before transfer learning |
| Karlan & List (2007) arm rates (`n=50,083`), CIs & covariate balance | **Observed** | [external_data_summary.json](file:///Users/hmarquardt/aifurgood/artifacts/public/external_data_summary.json) | 2005 US direct-mail context; does NOT predict Malaysian online conversion |
| Austin Animal Center intakes/outcomes (`173,812` / `173,775`) | **Observed** | [external_data_summary.json](file:///Users/hmarquardt/aifurgood/artifacts/public/external_data_summary.json) | US municipal shelter benchmark; geographic/policy transport gap |
| Predicted Pawpularity $\hat{p}(x)$ scored on Adoption listings (Phase 0B) | **Derived** (planned) | [hypothesis-register.md](file:///Users/hmarquardt/aifurgood/research/hypothesis-register.md) | Model prediction proxy; MUST NOT be called observed engagement |
| Cloud/MAU operating cost projections per 1,000 MAU (Phase 0B) | **Estimated** (planned) | [hypothesis-register.md](file:///Users/hmarquardt/aifurgood/research/hypothesis-register.md) | Extrapolated from measured M2 runtime/RAM (`238.24 img/s` decode) |
| Need-weighted budget simulation & concurrency stress tests (Phase 0B) | **Synthetic** (planned) | [baseline-experiment-matrix.md](file:///Users/hmarquardt/aifurgood/research/baseline-experiment-matrix.md) | Tests integer ledger invariants & algorithmic coverage only |

---

## 4. Invalid, Unsupported, or Revised Assumptions

1. **Assumption tested:** *"The Adoption Prediction directory might be empty as shown in Kaggle Data Explorer."*  
   **Finding:** **False.** Locally, `petfinder-adoption-prediction/` contains `163,871` files (`2.31 GB`), including `14,993` labeled train records, `58,311` train images, `58,311` Vision metadata JSONs, and `14,442` NLP sentiment JSONs.
2. **Assumption tested:** *"Pawpularity photo-composition flags might carry actionable predictive signal on their own."*  
   **Finding:** **Unsupported (`R^2 = 0.000083`).** A 5-fold grouped Ridge regression on all 12 binary flags scores `RMSE = 20.5901` vs. `20.5910` for the constant mean. Visual pixel representations are essential, and near-duplicate label noise (`9.0`-point median spread) caps achievable RMSE.
3. **Assumption tested:** *"Adoption and Pawpularity are disjoint datasets unless proven otherwise (or conversely, can be joined via ID)."*  
   **Finding:** **Nuanced reality:** ID joining is impossible (`0` ID overlap, incompatible 9-hex vs. 32-hex IDs), **yet `2,101` (`21.2%`) of Pawpularity images perceptually match Adoption images (`dhash <= 4`)**, including `96` exact SHA-256 matches. Naive cross-dataset evaluation would leak ~2,100 listings across train/test!
4. **Assumption tested:** *"`Sterilized == Yes` or `Vaccinated == Yes` improves adoption speed."*  
   **Finding:** **Counter-intuitive observed pattern:** In raw PetFinder listings, `Sterilized == Yes` (`41.6%` class 4) and `Vaccinated == Yes` (`32.1%` class 4) have **slower** recorded adoption than `No` (`21.4%` and `23.1%`), likely reflecting age/stay-length confounding (older pets arrive sterilized, or long-stay shelter pets get sterilized while listed). Mutable snapshot variables must be audited carefully in H1.
5. **Assumption tested:** *"Harvard Dataverse (`doi:10.7910/DVN/27853`) and Socrata `rows.csv` endpoints allow frictionless unauthenticated API downloads."*  
   **Finding:** **False in Dec 2026.** Dataverse requires interactive `guestbookID 80` on direct API file access (and openICPSR requires login), resolved legitimately via the exact size-verified (`5,367,918` bytes) `CC0-1.0` Stata file on `gsbDBI/ExperimentData`. Socrata `/api/views/{id}/rows.csv` returned `HTTP 410 Gone`, resolved via paginated SODA `/resource/{id}.csv` endpoints.

---

## 5. Discovered Research Opportunities

1. **Paired Visual-Engagement vs. Adoption-Speed Diagnostic Subset:** The `~2,101` perceptually matched Adoption–Pawpularity listings provide a unique natural audit set (held strictly out of Pawpularity model training) to test whether **observed** platform page-view engagement aligns with or diverges from real adoption difficulty after controlling for `Age`, `Breed`, `Type`, and `RescuerID`.
2. **Diminishing-Returns Sponsor Match Efficiency:** Replicating Karlan & List (2007) confirmed that `1:1` matching delivers `$0.132` incremental donor USD per sponsor dollar vs. `$0.104` (`2:1`) and `$0.044` (`3:1`), reinforcing that **abstaining or capping at `1:1`** is a strong baseline before testing any ML-personalized match policy.
3. **Rescuer-Normalized Need Identification:** With `54.3%` of listings coming from just `10%` of rescuers and strong state skew (`83.8%` Selangor + KL), Phase 0B can compare rescuer-agnostic animal need scores against state/shelter concentration fairness constraints.

---

## 6. Resource Consumption Profile (M2 16 GB)

- **Disk footprint:** Competition data `3.28 GB`; acquired external data `59.8 MB` (`AER merged.dta` `5.1 MB`, Austin CSVs `54.9 MB`); `.venv` + `artifacts/` well within `103.7 GB` free space.
- **Observed compute & RAM:** Full 173k-file inventory `37.63s` (`131.4 MB` peak traced RAM); Adoption EDA `10.13s`; Pawpularity EDA `24.52s`; Cross-dataset `72.8k × 9.9k` perceptual hashing `22.75s`; PIL `224×224` decode benchmark `238.24 img/s` single-threaded (`1.47 MB` traced RAM). Local M2 hardware easily supports Phase 0B feature caching and gradient-boosted / frozen-backbone modeling without cloud GPUs.
