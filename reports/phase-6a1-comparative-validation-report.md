# Phase 6A.1 — multi-shelter comparative validation report and Phase 6B model recommendation

**Date:** 2026-12-18 · **Status: STOPPED AT THE MODEL SELECTION GATE.** Research only: no application change, no deployment, no paid runtime API, no restricted-data publication, no new model weights shipped. Existing application and feature freeze remain in force.

## 0. Recommendation

**Recommended model for Phase 6B:** the **pooled multi-shelter discrete-time competing-risks LightGBM model** (equal total weight per shelter; weekly intervals 0–11 over an 84-day horizon; causes: Adoption, Transfer/Other_Exit, Return_to_Owner, Euthanasia_Died).

- Use the **pooled model (without site indicator)** as the base model for a **new/unseen site** such as a Malaysian charity (no local training history). Label outputs as **external US multi-shelter prior estimates**, with explicit non-Malaysian/transportability warning, model uncertainty and operator editability.
- Use the **site-aware pooled model (pooled + shelter indicator)** only when the deployment site has **sufficient local historical fit data** (as in the five validated US shelters); chronological validation shows this is the best performer there (macro adoption Brier **0.1617**, AUROC **0.8169**, duration MAE **15.9 days**, excess requested days **15.1**).
- **Reject Austin-only** as the primary model (chronological macro Brier 0.2083, AUROC 0.6435, duration MAE 23.4 days, excess requested days 34.5).
- **Reject the simple one-parameter site hazard-scale calibration** (alpha grid on held-out fit): although it lowers shortfall rate (0.124), it badly distorts duration/over-budget metrics (duration MAE **28.9 days**, bias **+16.3 days**, excess requested days **46.7**) and is not justified.
- **Do not use the restricted PetFinder.my archive or any PetFinder-derived weights** in Phase 6B; it supports only a local grouped/interval-censored listing model, not care-runway duration (see `reports/phase-6a1-malaysian-sea-assessment.md`).
- **Do not claim Malaysian validation** from any US multi-shelter result. A Malaysian partner pilot with local data/consent is required before local calibration or validation claims.

**Bottom line on the Phase 6A.1 question:** additional public datasets **materially improve chronological in-site performance** versus Austin-only and shelter-specific statistical baselines (roughly −20% adoption Brier, +0.17 AUROC, −7.4 days duration MAE, −19.5 excess days vs Austin-only), but **cross-shelter calibration and base-rate transport remain the limiting weakness** (LOSO Brier 0.2746 vs 0.2159 local baseline); site indicators help when local data exists, and simple hazard scaling is not an adequate substitute.

## 1. Data inventory (summary)

Full inventory: `reports/phase-6a1-dataset-inventory.md` · `artifacts/public/phase6a1_dataset_inventory.json` · local manifests `data/external/<shelter>/SOURCE.json` (raw data gitignored).

| Shelter | Licence / redistribution | Raw dog/cat rows | Harmonized episodes | Fit / eval |
|---|---|---:|---:|---:|
| Austin (prior, reused) | Public domain — redistributable | 163,853 clean episodes historically | 138,476 (intakes <2023) | 107,088 / 22,516 |
| Sonoma | County Terms of Use; no explicit open licence — local research only | 31,984 | 31,984 | 22,337 / 5,942 |
| Long Beach | CC BY 4.0 (attribution) | 46,245 | 46,245 | 32,632 / 9,362 |
| Louisville | PDDL | 64,541 | 64,541 | 40,651 / 19,711 |
| Dallas | No explicit licence; City Open Data Policy — local research only | 232,401 | 191,197 (41,204 intermediate FOSTER/TREATMENT outcomes dropped) | 139,026 / 45,020 |
| **Total** | | | **472,443** | **341,734 / 102,551** |

**Missingness across shelters:** age missing Sonoma 19.2%, Long Beach 3.5%, Louisville/Dallas 100%; mixed breed missing Long Beach 100%; neutered missing Dallas 100%; condition unknown Louisville 100%. Missing indicators are retained; features available at intake only. Full details: dataset inventory §4.

**Harmonization/protocol:** chronological fit/eval windows per shelter (Austin preserved: fit <2020, eval 2021–2022, **2023–2025 excluded**; Sonoma fit <2023 / eval 2023–2025H1; Long Beach <2024 / 2024–2025; Louisville <2025 / 2025–2026H1; Dallas <2024 / 2024–2025H1). Evaluation cohorts require complete 84-day follow-up (terminal event or follow-up ≥84 days). No evaluation cohort was used for model selection or tuning. Missing outcome dates censored at dataset cutoff. Animal keys hashed; no IDs published.

## 2. Experimental design

**Models compared**
1. **Austin-only ML:** weekly competing-risks LightGBM trained on Austin fit (<2020) only, common features.
2. **Pooled multi-shelter ML:** same model trained on all five fit periods; equal total weight per shelter; common features.
3. **Pooled + site indicator:** same as pooled plus five shelter one-hot indicators (site-aware; for known sites).
4. **Leave-one-shelter-out (LOSO) pooled:** for each held-out shelter, trained on the other four shelters' fit periods (no site indicator); evaluated on held-out eval cohort.
5. **LOSO pooled + site calibration:** pooled-LOSO plus one scalar hazard multiplier alpha chosen on the held-out shelter's **FIT period only** (grid 0.20–2.50 step 0.05; minimize mean adoption Brier at 28/56/84d). No eval tuning.
6. **Shelter-specific AJ baseline:** Aalen–Johansen weekly cause-specific hazards by species × age band from the target shelter's own fit period (fallback to shelter overall when a stratum has <100 episodes).
7. **Pooled AJ baseline:** species × age Aalen–Johansen from pooled fit (chronological) or other-shelter fit (LOSO).

**Features (common):** species; log age, log-age squared, age-missing; mixed-breed + missing; neutered + missing; intake type Stray / Owner_Surrender / Other (Unknown reference); condition Normal / Injured / Sick_or_Medical / Other (Unknown reference). Site one-hot only in the site-aware model. Weekly discrete-time survival rows weeks 0–11 (84 days), events after day 84 censored. No post-intake fields; no IDs/names/descriptions.

**Product metrics:** adoption CIF Brier/AUROC at 28/56/84 days; other-exit CIF at 84 days; **care-duration error** (restricted mean days ≤84: MAE and bias); **quantile coverage** of predicted 50% (q25–q75) and 80% (q10–q90) intervals; **fundraising target** = predicted 80th-percentile time-to-exit (weekly boundary): shortfall rate (observed days > requested), mean shortfall days, mean excess requested days; **subgroup performance** by species; cross-shelter generalization via LOSO.

## 3. Chronological validation (each shelter's later eval window; tests in-site deployment with historical data)

**Macro average across five shelters (equal shelter weight):**

| Model | Adoption Brier (84d) | Adoption AUROC (84d) | Duration MAE (days) | Duration bias (days) | 80% interval coverage | Shortfall rate | Mean shortfall (days) | Mean excess requested (days) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shelter AJ baseline | 0.2159 | 0.6146 | 19.60 | 3.25 | 0.9113 | 0.1983 | 5.00 | 22.13 |
| Pooled AJ baseline | 0.2221 | 0.5851 | 18.77 | 1.20 | 0.8878 | 0.2171 | 5.95 | 17.31 |
| Austin-only ML | 0.2083 | 0.6435 | 23.36 | 8.22 | 0.9076 | 0.1768 | 5.04 | 34.52 |
| **Pooled ML** | **0.1666** | **0.8118** | **16.48** | **2.22** | **0.9099** | **0.1809** | **4.19** | **16.11** |
| **Pooled + site ML** | **0.1617** | **0.8169** | **15.91** | **1.75** | **0.9000** | **0.1883** | **4.27** | **15.05** |

**Pooled + site per-shelter (adoption 84d Brier / AUROC; duration MAE; shortfall; excess):**

| Shelter (eval n) | Brier | AUROC | Pred / obs adoption | Duration MAE | 80% cov | Shortfall | Excess days |
|---|---:|---:|---:|---:|---:|---:|---:|
| Austin (22,516) | 0.2214 | 0.7357 | 42.3% / 54.0% | 18.01 | 0.8907 | 23.3% | 15.94 |
| Sonoma (5,942) | 0.0787 | 0.9486 | 22.4% / 23.0% | 17.12 | 0.8342 | 30.3% | 11.12 |
| Long Beach (9,362) | 0.1380 | 0.8771 | 26.3% / 30.0% | 17.99 | 0.9511 | 14.0% | 22.15 |
| Louisville (19,711) | 0.1502 | 0.8416 | 26.7% / 30.8% | 14.96 | 0.8782 | 16.2% | 12.70 |
| Dallas (45,020) | 0.2201 | 0.6814 | 45.3% / 39.6% | 11.49 | 0.9460 | 10.4% | 13.34 |

**Subgroup range (pooled + site, across shelters):** Dog adoption84 AUROC 0.687–0.939, Cat 0.684–0.944; target shortfall 7.7–31.4% by species/shelter. Dallas remains the hardest site (lowest AUROC), consistent with its activity-based/no age-sex harmonization.

**Findings:** pooled/site-aware models beat both baselines and Austin-only on discrimination, duration MAE, bias and excess requested days; 80% interval coverage is close to nominal (0.90) and shortfall rates near the nominal 20% target. Site indicator adds a small consistent gain over pooled (Brier −0.005, MAE −0.56 d, excess −1.06 d).

## 4. Leave-one-shelter-out (cross-shelter generalization; new site without local training history)

**Macro average across five held-out shelters:**

| Model | Adoption Brier (84d) | Adoption AUROC (84d) | Duration MAE (days) | Bias (days) | 80% interval coverage | Shortfall rate | Mean shortfall (days) | Excess requested (days) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shelter AJ baseline | 0.2159 | 0.6146 | 19.60 | 3.25 | 0.9113 | 0.1983 | 5.00 | 22.13 |
| Pooled AJ baseline (LOFO) | 0.2401 | 0.5569 | 20.30 | 3.20 | 0.8893 | 0.2068 | 6.10 | 24.13 |
| Austin-only ML | 0.2083 | 0.6435 | 23.36 | 8.22 | 0.9076 | 0.1768 | 5.04 | 34.52 |
| **Pooled LOSO ML** | **0.2746** | **0.7088** | **18.97** | **1.13** | **0.8475** | **0.2497** | **7.07** | **16.61** |
| Pooled LOSO + site-calibrated alpha | 0.2677 | 0.7036 | **28.91** | **16.31** | **0.8983** | **0.1243** | **3.34** | **46.71** |

**Per-shelter LOSO pooled vs shelter baseline (adoption Brier / AUROC):** Austin 0.4458 / 0.6052 vs 0.2558 / 0.5778; Sonoma 0.1176 / 0.8903 vs 0.1536 / 0.7989; Long Beach 0.1495 / 0.8413 vs 0.2098 / 0.6579; Louisville 0.2829 / 0.6341 vs 0.2194 / 0.5545; Dallas 0.3774 / 0.5731 vs 0.2407 / 0.4839. Site-calibration alphas chosen: Austin 0.65, Sonoma 1.40, Long Beach 0.30, Louisville 0.45, Dallas 0.50.

**Findings:**
- **Discrimination transfers** better than local baselines in every held-out shelter (AUROC 0.709 vs 0.615 macro; pooled LOSO) and duration MAE improves (18.97 vs 19.60) — additional data helps ranking and overall duration.
- **Calibration/base rates do not transfer**: pooled-LOSO Brier 0.2746 worse than local baseline 0.2159, shortfall rate 25.0% vs 19.8%; e.g., Austin held-out predicted adoption 13% vs observed 54%, Louisville 3.8% vs 30.8%, Dallas 2.2% vs 39.6%. Shelter base rates range ~23–54% at 84 days.
- **Simple hazard-scale site calibration is not adequate:** it improves shortfall rate (0.124) but creates huge excess requested days (46.7) and duration bias (+16.3 days), and distorts adoption Brier only slightly. Do not recommend it.
- **Implication:** the site indicator/known-site model is valuable where local historical data exists; for a genuinely new site, a pooled model is a reasonable **external prior** for discrimination/duration but requires **local recalibration/hierarchical adaptation** once local data exist, and cannot support shortfall/target claims in Malaysia.

## 5. Malaysian transportability and restricted archive

Full assessment: `reports/phase-6a1-malaysian-sea-assessment.md`; aggregate-only feasibility: `artifacts/public/phase6a1_malaysian_archive_feasibility.json`.

- No public Malaysian/Southeast Asian historical animal-level shelter intake/outcome dataset was located. PawsitivID (635 datasets) has no Malaysia/Singapore entries; Thailand/Indonesia/Philippines appear only in a non-animal-level population-estimate dataset. Taiwan Animal Adoption is East Asia and an active-listing snapshot.
- The restricted local PetFinder.my Adoption Prediction archive supports only a **grouped/interval-censored listing-outcome model** (five AdoptionSpeed bins; bin 4 right-censored >100 days; no dates, no competing outcomes, no total care time). Local-only feasibility (no row-level data/weights published): frozen grouped holdout (3,005; RescuerID overlap 0), 5-class interval model QWK **0.2927** (majority baseline 0.0000), Class-4 AUROC **0.7568**, Class-4 Brier **0.1669**.
- **Do not equate time from listing to adoption with total time in care.** This archive cannot validate care-runway duration and must not be used to train deployable weights or appear in public artifacts.

## 6. Model artifact, inference cost and public notebook reproducibility

From `scripts/57_phase6a1_model_cost_check.py` → `artifacts/public/phase6a1_model_cost_check.json`:

- Pooled model: **500 trees** (100 estimators × 5 classes); serialized tree JSON estimate **2.91 MB** (vs 267 KB Austin advisory comparator).
- LightGBM CPU inference: **0.048 ms per profile** for all 12 weekly steps (~20,987 profiles/s); no GPU, no paid API, no external LLM. Production pure-Python export will be slower and needs size optimisation (fewer trees / pruning / compressed JSON / reduced class count) in Phase 6B; budget remains tiny compared with hosting.
- Public notebook reproducibility: raw data is **not** in the public repo; notebook can download/attach official public sources with SHA-256 verification from `SOURCE.json`. Austin (public domain), Long Beach (CC BY 4.0 with attribution) and Louisville (PDDL) are redistributable; Sonoma and Dallas lack explicit open redistribution licences, so the public notebook should download them from official portals (or exclude them from attached public copies) rather than redistribute raw records. Harmonization and validation scripts are deterministic (seed 42), no restricted PetFinder.my data/weights, CPU-only, ~1–3 min locally.

## 7. Limitations

- All five sources are US municipal/county shelters; none is Malaysian. Base rates and policies differ sharply (84-day adoption 23–54%).
- Feature availability differs (Louisville/Dallas no age; Dallas no sex; Long Beach no breed; Louisville no condition). Missing indicators prevent false completeness but limit transfer.
- Dallas is activity-based: FOSTER/TREATMENT rows dropped (41,204), duplicate animal+intake pairs retained (482), no age/sex; Dallas results are the weakest (AUROC 0.68 in-site, 0.57 LOSO).
- Outcome definitions differ (transfer vs rescue vs foster, TNR/community cat, administrative closures); coarse harmonization cannot eliminate definitional/policy differences.
- Evaluation uses complete 84-day cohorts; right-censored/incomplete episodes excluded; episode-level independence ignores repeat-animal clustering (no cluster bootstrap in this pass).
- Austin 2023–2025 previously frozen holdout untouched; 2021–2022 evaluation was visible to earlier development fits; no prospectively untouched external test.
- Site calibration is a single scalar hazard multiplier; more flexible hierarchical models need local data and were not justified by these results.
- Restricted PetFinder archive is listing-level interval data only, not care duration; no deployable weights.

## 8. Reproducibility and files

| Step | Script / artifact |
|---|---|
| Acquire datasets + checksums | `scripts/52_phase6a1_acquire_datasets.py` → `data/external/*/SOURCE.json`, `artifacts/public/phase6a1_acquisition_run.json` |
| Harmonize episodes + audit | `scripts/53_phase6a1_harmonize_shelters.py` → `data/derived/phase6a1_harmonized_episodes.parquet` (gitignored), `artifacts/public/phase6a1_harmonization_audit.json` |
| Multi-shelter validation | `scripts/54_phase6a1_multi_shelter_validation.py` → `artifacts/public/phase6a1_multi_shelter_validation.json` (~95 s) |
| Malaysia archive feasibility | `scripts/55_phase6a1_malaysian_archive_feasibility.py` → aggregate-only `artifacts/public/phase6a1_malaysian_archive_feasibility.json` |
| Dataset inventory | `scripts/56_phase6a1_dataset_inventory.py` → `artifacts/public/phase6a1_dataset_inventory.json`; `reports/phase-6a1-dataset-inventory.md` |
| Model cost/reproducibility | `scripts/57_phase6a1_model_cost_check.py` → `artifacts/public/phase6a1_model_cost_check.json` |
| Malaysian/SEA assessment | `reports/phase-6a1-malaysian-sea-assessment.md` |

## 9. Owner decisions at the Phase 6A.1 model selection gate

1. **Approve the Phase 6B model direction:** pooled multi-shelter discrete-time competing-risks model as the base (site-aware variant only when a site has local fit history); no Austin-only primary; no scalar α calibration; no restricted PetFinder weights.
2. **Decide how to label a Malaysian deployment:** external US prior, not Malaysian validation; planning estimate only; operator-editable target; uncertainty and transportability warnings; local pilot needed before local calibration claims.
3. **Decide whether to pursue a Malaysian partner pilot / local data collection** before/with Phase 6B; this is the only route to local calibration evidence.
4. **Approve Phase 6B model export/compute detail:** optimise artifact size (2.91 MB current serialised trees vs 267 KB advisory JSON) and pure-Python scorer; keep no paid runtime API; keep model advisory/planning-only and never funding/eligibility/ranking.
5. **Keep dataset licensing boundaries:** Sonoma/Dallas raw records local-only (no explicit redistribution licence); Austin public domain, Long Beach CC BY 4.0 (attribution), Louisville PDDL; no PetFinder.my raw data/weights in public artifacts.

**Stopped at the Phase 6A.1 model selection gate.**
