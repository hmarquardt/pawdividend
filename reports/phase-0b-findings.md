# Phase 0B Empirical Research Findings

**Project:** PetFinder.my AI Fur Good  
**Phase:** 0B — Empirical Research and Mechanism Validation (Workstreams 1–8)  
**Hardware:** Apple Silicon M2 (8 logical cores, 16 GB unified RAM)  
**Date:** 2026-12-17  

---

## Executive Summary

Phase 0B executed all 13 preregistered experiments (`EXP-001` through `EXP-012` plus `EXP-007-linkage`) under deterministic seeding (`GLOBAL_SEED = 42`), frozen `80/20` holdouts, strict Rescuer + duplicate-cluster + cross-dataset isolation, and zero restricted-ID publication.

Four core empirical findings reshape our product and mechanism direction:

1. **Animal adoption-difficulty and visual-attention signals are real and measurable (`observed` / `derived`):** Using strictly Rescuer+ExactImage-grouped validation, a lightweight LightGBM ordinal pipeline (`A6`) predicts PetFinder `AdoptionSpeed` at holdout `QWK=0.4150` (`[0.3658, 0.4664]`) and prolonged stay (`Class 4 >100d`) `AUROC=0.7746` (`[0.7486, 0.7979]`), vs empirical baseline `QWK=0.0`, `AUROC=0.5000`. Even strictly pre-outcome static features (`A1`) achieve `QWK=0.3200`, `AUROC=0.7281`. On Pawpularity, frozen `ConvNeXt-Tiny` / combined ridge embeddings reach holdout `RMSE=18.1927` (`[17.4860, 18.8901]`, Spearman `rho=0.4341`), clearing the `<19.09` gate—while the **negative result** holds for the 12 photo-composition binary flags alone (`RMSE=20.7557` vs constant mean `20.7307`).
2. **Cross-dataset image linkage is real (`observed`)—and severely selected:** Validating `9,912` Pawpularity images against `72,776` Adoption images confirms `2,207` matches across Tiers 1–3 (`97` Tier-1 exact SHA-256, `2,076` Tier-2 perceptual matches, `34` Tier-3 borderline matches), requiring `2,115` Pawpularity images (`21.338%`) to be quarantined from transfer training. Within unique 1-to-1 linked records (`Cohort B`, `n=1,569`), observed Pawpularity associates negatively with Class-4 non-adoption (`adjusted OR=0.7645`, `p=1.07e-5`), yet linked listings carry severe selection bias (`43.85%` Class 4 vs `27.99%` full corpus; `SMD=+0.3455`) and unknown temporal ordering.
3. **Personalized ML match targeting fails to beat uniform `1:1` matching (`observed`, critical negative result):** On the untouched `20%` Karlan & List randomized holdout (`n=10,017`), `fixed_1to1` (`+$37.15/1k [-406.21, +512.64]`) is statistically indistinguishable from **every** learned AIPW uplift or interpretable RFM targeting rule (`learned_50pct +$74.24/1k [-146.65, +368.22]`; all Holm-Bonferroni adjusted `p=1.0`). Economically (`estimated`), matching only beats a direct sponsor grant (`$1,657.24/1k`) if **unspent match reserves automatically revert** to charity/beneficiaries (`$1,694.38`–`$1,731.47/1k`), rather than returning to sponsors (`$1,155.82/1k`).
4. **Pareto need-weighted allocation and local ONNX+LightGBM inference achieve equity and extreme efficiency (`synthetic` + `observed`):** At a `40%` sponsor budget cap (`synthetic`), `hybrid_pareto_lam_0.50` lifts high-adoption-risk animal coverage from `17.66%` (popularity allocation) to `97.57%` and lowers rescuer Gini from `0.7982` to `0.7439`. A 16-thread SQLite WAL stress harness (`2,000` requests) verifies `0` duplicate credits and `0` overspend cents in `0.038 s`, while ONNX `MobileNetV3-Large` (`11.33 MB`, `5.816 ms` warm p50) + LightGBM (`1.156 MB`, `0.040 ms`) + SQLite WAL sustains `9,508.8 RPS` locally (`estimated $1.01/mo` per `1k` MAU).

> **Evidence discipline:** Throughout this report, `observed` denotes directly measured historical or local benchmark outputs; `derived` denotes strictly out-of-sample model predictions; `estimated` denotes counterfactual budget or cloud pricing projections; `synthetic` denotes simulated care costs, donor responses, and stress workloads.

---

## 1. Experimental Integrity & Split Manifests (Workstream 1)

Before any model fitting, `scripts/07_build_split_manifests.py` froze dataset checksums (`artifacts/public/dataset_checksums.json`), environment lock metadata (`134` packages, `uv.lock` SHA-256 `217baf20c633...`), and private parquet split manifests (`artifacts/private/splits/`):

- **PetFinder Adoption (`n=14,993`):** Connected components built over shared `RescuerID` AND exact image SHA-256 (`5,558` components, max component size `730`, `0` cross-rescuer overlaps). Frozen `80/20` holdout (`dev=11,988`, `holdout=3,005`) plus 5-fold `StratifiedGroupKFold` (`0` rescuer or component overlap across any fold or holdout).
- **PetFinder Pawpularity (`n=9,912`):** Partitioned into `9,883` near-duplicate perceptual clusters (`dhash/phash <= 4`) across both a **standard** `80/20` grouped split (`holdout=1,983`) and a **transfer-safe** split that excludes `2,115` images (`21.338%`) overlapping Adoption or connected components, retaining `7,797` images (`dev=6,237`, `holdout=1,560`).
- **Karlan & List (`n=50,083`):** Frozen stratified `80/20` donor split (`dev=40,066`, `holdout=10,017`) preserving exact control (`~33.3%`) and match-ratio distributions.
- **Process Peak Memory:** Instrumented via OS-level `resource.getrusage(RUSAGE_SELF).ru_maxrss` (`bytes -> MiB`), staying below `1,730 MB` across all scripts (well within the `4 GB` target on `16 GB` unified RAM).

---

## 2. Adoption Difficulty Modeling (`EXP-001`–`EXP-003`, Workstream 2)

Using the untouched holdout (`n=3,005`), all candidate models and mandatory ablations were evaluated cleanly without `RescuerID` as a predictive feature (retained strictly for grouping).

![Phase 0B Adoption Model Comparison](../artifacts/public/figures/phase0b_adoption_model_comparison.png)

| Model Variant / Ablation | Feature Scope | Holdout QWK (`95% CI`) | Holdout Class-4 AUROC (`95% CI`) | Class-4 Brier | Holdout MAE |
|---|---|---:|---:|---:|---:|
| `baseline_majority` | Constant class (`4`) | `0.0000` | `0.5000` | `0.7196` | `1.4842` |
| `baseline_empirical_prior` | Fold empirical prior | `0.0000` | `0.5000` | `0.2015 [0.1622, 0.2483]` | `1.0439` |
| `A1_static_ordinal_logistic` | Pre-outcome static only | `0.2987 [0.2319, 0.3698]` | `0.6874 [0.6570, 0.7198]` | `0.1829` | — |
| `A1_static_lgbm_ordinal` | Pre-outcome static only | `0.3200 [0.2655, 0.3723]` | `0.7281 [0.6759, 0.7619]` | `0.1748` | `0.9927` |
| `A2_no_fee_photo_lgbm_ordinal` | Snapshot w/o `Fee`, `PhotoAmt` | `0.3182 [0.2498, 0.3836]` | `0.7432 [0.7037, 0.7744]` | `0.1700` | — |
| `A3_snapshot_ordinal_logistic` | Static + snapshot tabular | `0.3375` | `0.7261` | `0.1724` | — |
| `A3_snapshot_lgbm_multiclass` | Static + snapshot tabular | `0.3377` | `0.7596` | — | — |
| `A3_snapshot_lgbm_hazard` | Discrete interval hazard | `0.3384` | `0.7559` | — | — |
| **`EXP-001` (`A3_snapshot_lgbm_ordinal`)** | Static + snapshot tabular | `0.3457 [0.2773, 0.4033]` | `0.7623 [0.7213, 0.7919]` | `0.1646 [0.1306, 0.2041]` | `0.9717` |
| **`EXP-002` (`A4_plus_text_lgbm_ordinal`)** | `A3` + TF-IDF SVD + Sentiment | `0.3544 [0.2872, 0.4147]` | `0.7646 [0.7235, 0.7918]` | `0.1641 [0.1293, 0.2040]` | `0.9275` |
| `A5_plus_vision_meta_lgbm_ordinal` | `A4` + Cloud Vision JSON stats | `0.3865 [0.3338, 0.4352]` | `0.7745 [0.7429, 0.8007]` | `0.1617` | — |
| **`EXP-003` (`A6_full_with_emb_lgbm_ordinal`)** | `A5` + MobileNet/ConvNeXt PCA | **`0.4150 [0.3658, 0.4664]`** | **`0.7746 [0.7486, 0.7979]`** | `0.1622 [0.1310, 0.2008]` | **`0.8795`** |

**Key Takeaways (`observed`):**
- Adding snapshot fields (`Sterilized`, `Vaccinated`, `Fee`, `PhotoAmt`) over static `A1` increases `QWK` from `0.3200` to `0.3457` (`+0.0257`), showing real signal exists strictly prior to mutable shelter updates, while cautioning against causal interpretation of `Sterilized`/`Fee`.
- Adding TF-IDF + Sentiment (`EXP-002`, `QWK=0.3544`) improves over `EXP-001` by `+0.0087`, falling short of the `+0.020` text-branch gate. Conversely, Vision metadata + frozen CNN/ConvNeXt embeddings (`EXP-003`, `QWK=0.4150`, `PR-AUC4=0.5716`, `ECE4=0.0228`, `LogLoss=1.3759`) gain `+0.0606` QWK over `EXP-002`, clearing the `+0.015` gate.
- Holdout subgroup audit on `A6`: Dogs (`QWK=0.4379`, `AUROC4=0.7999`) outperform Cats (`0.3683`, `0.7475`); older pets (`>12m QWK=0.4539`) outperform young (`0-3m QWK=0.3434`); and geography remains consistent (`KL 0.4167`, `Selangor 0.3805`, Other states `0.4963`).

---

## 3. Visual Engagement Modeling (`EXP-005`–`EXP-007`, Workstream 3)

![Phase 0B Pawpularity Model Comparison](../artifacts/public/figures/phase0b_pawpularity_model_comparison.png)

On the near-duplicate grouped Pawpularity holdout (`n=1,983`, `observed`), lightweight frozen visual representations decisively outperform composition flags and pixel heuristics:

- **Constant Mean Baseline:** `RMSE=20.7307 [19.9106, 21.5342]`.
- **12 Composition Flags (`flags_12_ridge`, Negative Result):** `RMSE=20.7557`, Spearman `rho=-0.0001`—no signal beyond guessing the mean.
- **Image Quality/Size Stats (`quality_9_ridge`):** `RMSE=20.6796`, Spearman `rho=0.0863`.
- **Frozen `MobileNetV3-Large` + Ridge:** `RMSE=18.8781 [18.1612, 19.6275]`, `rho=0.3566` (already below the `19.09` gate).
- **Frozen `ConvNeXt-Tiny` + Ridge / PCA64-LGBM:** `RMSE=18.1892 [17.4323, 18.8589]` (`rho=0.4324`) and `18.0615 [17.3671, 18.7596]` (`rho=0.4168`).
- **`EXP-005` Selector (`combined_all_ridge`):** Dev OOF `18.0716`; Holdout `RMSE=18.1927 [17.4860, 18.8901]`, `MAE=13.4296`, Spearman `rho=0.4341 [0.3955, 0.4693]`, Pearson `r=0.4805`.
- **`EXP-006` Resolution Shift Sensitivity (`400 px`):** Aligning Pawpularity training resolution to Adoption median height (`400 px`) yields holdout `RMSE=18.1862` (`delta=-0.003` vs full-res), `rho=0.4309`, and `0.9908` rank correlation between full-resolution and `400 px` predictions.

---

## 4. Cross-Dataset Linkage Validation (`EXP-007-linkage` & `EXP-007`, Workstream 4)

Full methodology and caveats are documented in [cross-dataset-linkage-report.md](file:///Users/hmarquardt/aifurgood/reports/cross-dataset-linkage-report.md).

![Phase 0B Linkage Cohort and Association](../artifacts/public/figures/phase0b_linkage_cohort_and_association.png)

- **Confidence Tiers (`observed`):** Across `9,912` Pawpularity vs `72,776` Adoption images, `2,207` validated pairs emerge across Tiers 1–3 (`97` Tier-1 exact SHA-256 matches, `2,076` Tier-2 high-confidence `dhash<=4` perceptual matches, `34` Tier-3 borderline pairs), plus `40` Tier-4 noisy pairs and `72` one-to-many / `51` many-to-1 ambiguity conflicts.
- **Adjusted Association on Clean Unique Pairs (`observed`):** On `Cohort B` (`n=1,569`), higher observed Pawpularity associates with lower prolonged stay (`Spearman rho=-0.0933`; rescuer-clustered logistic `Class-4 adjusted OR=0.7645`, `p=1.07e-5`; ordered probit/logit `p=0.000131`; discrete hazard `p=0.000332`). `Cohort A` (`n=1,547`) yields `rho=-0.0957`, `adj Class-4 OR=0.7609` (`p=8.31e-6`).
- **Selection Bias & Causal Limit (`observed`):** Linked listings have `43.85%` Class 4 vs `27.99%` across all Adoption records (`SMD=+0.3455` on `AdoptionSpeed`). Temporal precedence is unknown, preventing causal claims.
- **Leak-Free Transfer Test (`EXP-007`, `derived`):** Excluding all `2,115` overlapping Pawpularity images gives a transfer-safe scorer (`holdout RMSE=18.0305 [17.2152, 18.9046]`, `rho=0.4662`). Scoring `12,961` non-overlapping Adoption profiles yields `rho=-0.194` (`p=3.76e-110`) against `AdoptionSpeed`, and adding derived $\hat{p}(x)$ (`A7`) on the non-overlapping holdout (`n=2,653`) lifts static `A1` from `QWK=0.3304 [0.2769, 0.3890]` (`AUROC4=0.7354`) to `QWK=0.3696 [0.3149, 0.4295]` (`AUROC4=0.7526`, `Brier4=0.1622`).

---

## 5. Austin Animal Center External Validation (`EXP-004`, Workstream 5)

Detailed analysis is in [austin-external-validation-report.md](file:///Users/hmarquardt/aifurgood/reports/austin-external-validation-report.md).

![Phase 0B Austin Competing Risks](../artifacts/public/figures/phase0b_austin_competing_risks.png)

- **Episode Reconstruction (`observed`):** Constructing chronological intake-to-outcome episodes over Austin `2013–2025` data produces `173,812` episodes (`163,853` clean Dog+Cat episodes) rather than naive `animal_id` Cartesian joins.
- **Competing Risks & Temporal Generalization (`observed`):** At 30 days, Aalen-Johansen cumulative incidence is `33.45%` Adoption, `26.55%` Transfer, `16.11%` Return-to-Owner, and `3.55%` Euthanasia/Died (treating non-adoption exits naively as adoptions or drops severely distorts shelter wait times). On strictly unseen `2023–2025` intakes (`n=21,785`), a `2013–2022` LightGBM model achieves `30d non-adoption AUROC=0.8149 [0.8093, 0.8203]` (`Brier=0.1673`) and `90d AUROC=0.8077 [0.8017, 0.8136]` (`Brier=0.1838`), externally corroborating age and intake-health disparities while respecting cross-country differences.

---

## 6. Causal Fundraising Evaluation (`EXP-008`–`EXP-009`, Workstream 6)

Full statistical tables are in [causal-fundraising-report.md](file:///Users/hmarquardt/aifurgood/reports/causal-fundraising-report.md).

![Phase 0B Causal Policy Comparison](../artifacts/public/figures/phase0b_causal_policy_comparison.png)

- **Statistical Power & Null Differentiation (`observed`):** Baseline balance and `33.32%` control assignment verify randomization in Karlan & List (`n=50,083`), but at a `~2%` response rate, 80% MDE on `dev` (`n=40,066`) is `1.015 pp` / `$0.627` per solicitation. On untouched holdout (`n=10,017`), `fixed_1to1` earns `+$37.15/1k [-406.21, +512.64]` (`eff=0.0438`), `learned_50pct` earns `+$74.24/1k [-146.65, +368.22]` (`eff=0.2734`), `learned_75pct` earns `+$103.78/1k [-158.51, +409.61]` (`eff=0.2644`), and `interpretable_rfm_dormant_eq_1` earns `+$40.17/1k [-271.26, +397.12]`. **Every policy yields Holm-Bonferroni `p = 1.0` against fixed `1:1`**—the historical analysis found no reliable improvement from personalization. Sparse response and heavy-tailed gifts limited power for heterogeneous effects.
- **Direct-Grant Counterfactual (`estimated`):** At equivalent `B0 = $847.19/1k` initial sponsor budget, an unconditional direct grant delivers `$1,657.24/1k` (`$810.05` donor + `$847.19` sponsor). Matching yields more total charity funds (`$1,694.38/1k` for `fixed_1:1`, `$1,731.47/1k` for `learned_50pct`) **only if unspent match reserves automatically revert to shelters**; if retained by sponsors, charity receipts drop to `$1,155.82/1k`.

---

## 7. Equitable Allocation & Ledger Invariants (`EXP-010`–`EXP-011`, Workstream 7)

![Phase 0B Allocation Pareto Frontier](../artifacts/public/figures/phase0b_allocation_pareto_frontier.png)

- **Efficiency-Equity Trade-offs (`synthetic`):** Across `20%`, `40%`, and `60%` sponsor budgets (`10` seeds) and care-cost noise sweeps (`sigma=0.0, 0.2, 0.4`), `popularity_based` (40% budget) covers `38.29%` overall needs, `41.67%` high-welfare needs, only **`17.66%` high-adoption-risk animals**, and yields highest rescuer concentration (`Gini=0.7982`). `coverage_maximizing` maximizes count (`64.05%` needs) by starving high-welfare animals (`3.11%`). **`hybrid_pareto_lam_0.50`** simultaneously covers `41.61%` overall needs, `41.90%` high-welfare needs, **`97.57%` high-adoption-risk animals**, and reduces rescuer Gini to `0.7439` (`max_overspend_cents=0`).
- **Atomic Integer-Cent Concurrency Gate (`EXP-011`, `synthetic` + `observed` SQLite WAL):** Under `16` concurrent threads issuing `2,000` mixed valid, duplicate-idempotency-key, budget-exceeding, and negative/malformed requests, exactly `200` valid entries committed (`800` dup rejected, `880` insufficient, `120` invalid) in `0.038 s` with **`0` duplicate credits** and **`0` overspend cents**.

---

## 8. Computational Efficiency & Process Safety (`EXP-012`, Workstream 8)

Detailed benchmarks are in [computational-efficiency-report.md](file:///Users/hmarquardt/aifurgood/reports/computational-efficiency-report.md).

![Phase 0B Efficiency Latency and Cost](../artifacts/public/figures/phase0b_efficiency_latency_cost.png)

- **Measured Local Performance (`observed`):** Exporting `MobileNetV3-Large` (`11.33 MB`) to ONNX Runtime CPU achieves `44.46 ms` cold start, `5.816 ms` warm p50 (`6.553 ms` p95), and `194.4 img/s` at batch 32 (`8.85x` faster than PyTorch CPU `51.472 ms`). `LightGBM` (`1.156 MB`) runs in `0.040 ms` warm p50; the linear Karlan policy runs in `0.032 ms`; and 8-thread `LightGBM + SQLite WAL` achieves `9,508.8 RPS` (`679.05 MB` peak RSS).
- **macOS OpenMP / Thread Safety (`observed`):** Co-importing `torch` and `lightgbm` in the same macOS ARM64 process caused a dual-`libomp` `SIGSEGV`, and sharing one `Booster` across threads was unstable. Isolating PyTorch export in a subprocess and serving cached ONNX + per-thread `Booster` instances eliminated all faults.
- **Estimated Monthly Hosting Costs (`estimated`):** `$1.01/mo` (`1k` MAU), `$2.58/mo` (`10k` MAU), and `$16.25/mo` (`100k` MAU) vs `$7.01` / `$62.58` / `$616.25` uncached external LLM APIs—zero restricted data ever leaves the host.

---

## 9. Consolidated Phase 0B Resource Consumption (`observed`)

| Pipeline Script / Experiment Group | Wall Seconds | Process Peak RSS (MiB) | Notes |
|---|---:|---:|---|
| `07_build_split_manifests.py` | `55.41` | `771.30` | Graph components + manifest parquet generation |
| `08_extract_embeddings.py` (MPS) | `650.93` | `1,110.42` | MobileNetV3 (`147.6–270.6 img/s`) & ConvNeXt-Tiny (`64.7–82.3 img/s`) |
| `09_investigate_linkage.py` (`EXP-007-linkage`) | `69.82` | `481.47` | Hash matching, logit/ordered/hazard models (`69.18 s` inside exp record) |
| `10_run_pawpularity_experiments.py` (`EXP-005`–`007`) | `75.98` | `1,727.23` | Max RSS across Phase 0B (still `<42%` of 4 GB ceiling) |
| `11_run_adoption_experiments.py` (`EXP-001`–`003`) | `228.93` | `673.31` | All ablations `A1`–`A7` + bootstrap intervals |
| `12_run_austin_validation.py` (`EXP-004`) | `39.87` | `740.48` | `39.24 s` logged for EXP-004 modeling + episode audit |
| `13_run_causal_fundraising.py` (`EXP-008`–`009`) | `4.11` | `253.69` | Cross-fitted AIPW, Holm tests, direct-grant counterfactuals |
| `14_run_allocation_sim.py` (`EXP-010`–`011`) | `13.19` | `147.56` | Multi-budget Pareto + 16-thread WAL ledger stress (`0.038 s`) |
| `15_run_efficiency_benchmarks.py` (`EXP-012`) | `7.13` | `679.05` | ONNX export subprocess + 8-thread serving benchmark (`6.41 s` logged) |
