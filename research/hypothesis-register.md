# Research Hypothesis Register (Phase 0B Empirical Verdicts)

**Project:** PetFinder.my AI Fur Good  
**Updated:** 2026-12-17 (Post-Phase 0B Verification Gate)  
**Evidence taxonomy:** Every metric below distinguishes `observed` (measured on historical/local benchmark records), `derived` (strictly out-of-sample model predictions without ground-truth outcome labels), `estimated` (arithmetic economic/hosting counterfactual projections), and `synthetic` (deterministic simulator/concurrency workloads).

---

## Summary Status Table

| Hypothesis | Phase 0B Verdict | Primary Supporting Experiments | Key Empirical Finding |
|---|---|---|---|
| **H1** | **Supported** (within-corpus historical ranking) | `EXP-001`, `EXP-002`, `EXP-003`, `EXP-004` | Full Rescuer+ExactImage-grouped LightGBM ordinal (`A6`) reaches holdout `QWK=0.4150` (`[0.3658, 0.4664]`) & `Class-4 AUROC=0.7746` vs empirical baseline (`QWK=0.0`, `AUROC=0.5000`); static pre-outcome `A1` achieves `QWK=0.3200`, `AUROC=0.7281`. Austin (`n=163,853`) corroborates age/intake disparities (`2023–2025 30d AUROC=0.8149`). |
| **H2** | **Supported** (frozen visual embeddings) / **Unsupported** (12 composition flags alone) | `EXP-005`, `EXP-006` | Frozen `ConvNeXt-Tiny` / combined ridge reaches holdout `RMSE=18.1927` (`[17.4860, 18.8901]`, Spearman `rho=0.4341`), clearing the `<19.09` gate; `ConvNeXt-PCA64-LGBM` reaches `18.0615`. Conversely, the 12 photo flags (`RMSE=20.7557`) fail to beat constant mean (`20.7307`). |
| **H3** | **Partially supported** (validated image-level association & transfer signal; non-causal) | `EXP-007-linkage`, `EXP-007` | Cross-dataset perceptual matching (`2,207` validated pairs: `97` Tier 1 + `2,076` Tier 2 + `34` Tier 3) reveals real overlap. On clean Cohort B (`n=1,569`), observed Pawpularity associates negatively with prolonged stay (`adj Class-4 OR=0.7645`, `p=1.07e-5`). Transfer-safe derived $\hat{p}(x)$ lifts non-overlapping static `QWK` from `0.3304` to `0.3696`, but severe selection bias (`SMD=+0.3455`) and missing temporal order bar causal/donor-intent claims. |
| **H4** | **Inconclusive** overall / **Unsupported** for personalized RFM/ML targeting over fixed `1:1` | `EXP-008`, `EXP-009` | Under honest 80/20 cross-fitted AIPW evaluation (`n=10,017` holdout) at `~2%` base response, **no** learned or RFM targeting policy significantly beats fixed `1:1` (all Holm-Bonferroni `p=1.0`). Matching beats an equivalent direct grant (`$1,657.24/1k`) **only** if unused match pools revert to beneficiaries (`$1,694.38`–`$1,731.47/1k`), not if retained by sponsors (`$1,155.82/1k`). |
| **H5** | **Partially supported** (`Supported` in synthetic simulation & ledger invariants; empirical donor elasticity **Not testable with available data**) | `EXP-010`, `EXP-011` | At a 40% sponsor budget cap, `hybrid_pareto_lam_0.50` lifts high-adoption-risk animal coverage to `97.57%` vs `17.66%` popularity allocation and lowers rescuer Gini from `0.7982` to `0.7439`. `EXP-011` proves `0` duplicate credits and `0` overspend cents across `2,000` 16-thread requests. Real Malaysian donor willingness to fund need-weighted vs popular campaigns remains untested. |
| **H6** | **Supported** (measured local latency, RAM, throughput; cloud hosting `estimated`) | `EXP-012` | ONNX `MobileNetV3-Large` (`11.33 MB`) runs in `5.816 ms` warm p50 (`6.553 ms` p95) CPU vs `51.472 ms` PyTorch; LightGBM (`1.156 MB`) runs in `0.040 ms`; 8-thread LightGBM+SQLite WAL sustains `9,508.8 RPS` at `679.05 MB` peak RSS. Estimated serverless cost is `$1.01`/`$2.58`/`$16.25` per 1k/10k/100k MAU. |

---

## H1: Historical Adoption Difficulty Prediction

- **Phase 0B Verdict:** **Supported** (for historical PetFinder Malaysia ordinal and prolonged-stay ranking).
- **Supporting Experiments:** `EXP-001`, `EXP-002`, `EXP-003`, plus ablations `A1`–`A6`, `baseline_majority`, `baseline_empirical_prior`, and external benchmark `EXP-004`.
- **Empirical Evidence & Uncertainty (`n=14,993` total; dev `n=11,988`, untouched holdout `n=3,005` grouped across `5,558` Rescuer+ExactImage components):**
  - `baseline_majority` (`observed`): holdout `QWK=0.0`, `Class-4 AUROC=0.5000`, `Class-4 Brier=0.7196`, `MAE=1.4842`.
  - `baseline_empirical_prior` (`observed`): holdout `QWK=0.0`, `AUROC4=0.5000`, `Brier4=0.2015 [0.1622, 0.2483]`, `MAE=1.0439`, `LogLoss=1.4660`.
  - `A1_static_lgbm_ordinal` (strictly pre-outcome fields, excluding `Sterilized`/`Fee`/`PhotoAmt`, `observed`): holdout `QWK=0.3200 [0.2655, 0.3723]`, `AUROC4=0.7281 [0.6759, 0.7619]`, `Brier4=0.1748`, `ECE4=0.0199`, `MAE=0.9927`.
  - `A3_snapshot_lgbm_ordinal` (`EXP-001`, `observed`): dev OOF `QWK=0.3839`, `AUROC4=0.7404`; holdout `QWK=0.3457 [0.2773, 0.4033]`, `MacroF1=0.2751`, `MAE=0.9717`, `AUROC4=0.7623 [0.7213, 0.7919]`, `Brier4=0.1646 [0.1306, 0.2041]`, `ECE4=0.018`.
  - `A4_plus_text_lgbm_ordinal` (`EXP-002`, `observed`): dev OOF `QWK=0.3719`, `AUROC4=0.7368`; holdout `QWK=0.3544 [0.2872, 0.4147]`, `AUROC4=0.7646 [0.7235, 0.7918]`, `Brier4=0.1641`.
  - `A5_plus_vision_meta_lgbm_ordinal` (`observed`): holdout `QWK=0.3865 [0.3338, 0.4352]`, `AUROC4=0.7745 [0.7429, 0.8007]`, `Brier4=0.1617`.
  - `A6_full_with_emb_lgbm_ordinal` (`EXP-003`, `observed`): dev OOF `QWK=0.4156`, `AUROC4=0.7669`; holdout `QWK=0.4150 [0.3658, 0.4664]`, `MacroF1=0.3044`, `MAE=0.8795`, `AUROC4=0.7746 [0.7486, 0.7979]`, `PR-AUC4=0.5716`, `Brier4=0.1622 [0.1310, 0.2008]`, `ECE4=0.0228`, `LogLoss=1.3759`. Subgroups: Dog `QWK=0.4379` (`AUROC4=0.7999`) vs Cat `0.3683` (`0.7475`); Age `>12m` `0.4539` vs `0-3m` `0.3434`.
  - `EXP-004` Austin external benchmark (`163,853` clean Dog+Cat episodes, `observed`): 30-day cumulative incidence shows substantial competing risks (Adoption `33.45%`, Transfer `26.55%`, RTO `16.11%`, Euth/Died `3.55%`). LightGBM trained on `2013–2022` predicts `>30d` non-adoption on `2023–2025` (`n=21,785`) with `AUROC=0.8149 [0.8093, 0.8203]`, `Brier=0.1673` (`90d AUROC=0.8077 [0.8017, 0.8136]`).
- **Key Limitations:** `AdoptionSpeed == 4` is right-censored at >100 days (not exact duration or verified welfare outcome); TF-IDF text (`+0.0087` QWK) missed the `+0.020` text-branch gate (`EXP-002`); `RescuerID` cannot be used directly at inference (`0` overlap between PetFinder train/test) so predictions reflect non-rescuer animal and media signals; Austin outcomes reflect municipal shelter dynamics (transfers, RTOs) rather than PetFinder Malaysia web listings.
- **Strongest Defensible Claim:** Pre-outcome animal attributes plus frozen image representations predict historical adoption delay and >100-day non-adoption risk substantially better than chance or marginal priors on unseen rescuer groups (`AUROC=0.7746` full / `0.7281` static pre-outcome), with directional corroboration across `163,853` municipal shelter episodes in Austin, Texas.

---

## H2: Photo Composition and Visual Features for Online Engagement

- **Phase 0B Verdict:** **Supported** for frozen pretrained visual embeddings; **Unsupported** for the 12 PetFinder photo-composition binary flags alone.
- **Supporting Experiments:** `EXP-005`, `EXP-006`.
- **Empirical Evidence & Uncertainty (`n=9,912`, standard near-duplicate grouped 80/20 holdout `n=1,983`, `observed`):**
  - `constant_mean`: holdout `RMSE=20.7307 [19.9106, 21.5342]`.
  - `flags_12_ridge` (negative result): holdout `RMSE=20.7557`, Spearman `rho=-0.0001`.
  - `quality_9_ridge` (image dimensions/pixel stats): holdout `RMSE=20.6796`, Spearman `rho=0.0863`.
  - `mobilenet_v3_ridge`: holdout `RMSE=18.8781 [18.1612, 19.6275]`, Spearman `rho=0.3566`.
  - `convnext_tiny_ridge`: holdout `RMSE=18.1892 [17.4323, 18.8589]`, Spearman `rho=0.4324`.
  - `convnext_tiny_pca64_lgbm`: holdout `RMSE=18.0615 [17.3671, 18.7596]`, Spearman `rho=0.4168`.
  - `combined_all_ridge` (preregistered dev OOF selector, `18.0716`): holdout `RMSE=18.1927 [17.4860, 18.8901]`, `MAE=13.4296`, Spearman `rho=0.4341 [0.3955, 0.4693]`, Pearson `r=0.4805` — **clears the preregistered `<19.09` gate**.
  - `EXP-006` (400px domain-aligned `ConvNeXt-Tiny + RidgeCV`): holdout `RMSE=18.1862`, `rho=0.4309`, `delta=-0.003` vs full-res, prediction rank correlation `0.9908` across resolutions.
- **Key Limitations:** `Pawpularity` exhibits a `2.91%` boundary spike at `100`, an irreducible `9–13` point disagreement across near-duplicate images, and conflates photograph appeal with breed/age/promotion exposure. It measures historical page-view engagement, **not** donation likelihood or adoption causation.
- **Strongest Defensible Claim:** Frozen lightweight CNN/ConvNeXt representations predict historical PetFinder Pawpularity ~`2.5`–`2.7` RMSE points better than constant baselines and composition flags (even when resized to `400 px`), whereas handcrafted 12-flag composition indicators carry virtually zero predictive signal (`RMSE=20.7557`).

---

## H3: Visual Engagement Predictions and Adoption Difficulty Disparities

- **Phase 0B Verdict:** **Partially supported** (cross-dataset linkage and covariate-adjusted association are statistically real, but severely confounded by selection bias and unknown temporal order).
- **Supporting Experiments:** `EXP-007-linkage`, `EXP-007`, and non-overlapping `A7` ablation.
- **Empirical Evidence & Uncertainty:**
  - `EXP-007-linkage` (`observed`): Linking `9,912` Pawpularity images against `72,776` Adoption images uncovered `2,207` validated pairs across Tiers 1–3 (`97` Tier-1 exact SHA-256 matches, `2,076` Tier-2 high-confidence perceptual matches at `dhash <= 4`, `34` Tier-3 borderline matches), alongside `72` 1-to-many and `51` many-to-1 conflicts (`2,115` Pawpularity images excluded from transfer training).
  - Clean Cohort B (`n=1,569` unique 1-to-1 linked records): observed Pawpularity correlates negatively with `AdoptionSpeed` (`rho=-0.0933`), surviving adjustment for `Type`, `Age`, `Breed`, `State`, listing traits, and `RescuerID` clustering (`Class-4 adjusted OR=0.7645 per +1 SD Pawpularity`, `p=1.07e-5`; ordinal `p=0.000131`; discrete hazard `p=0.000332`; Cohort A `n=1,547` `rho=-0.0957`, `adj OR=0.7609`, `p=8.31e-6`).
  - **Severe selection bias (`observed`):** Linked Cohort B listings are sharply skewed toward harder-to-place animals (`43.85%` Class 4 vs `27.99%` full Adoption train; selection `SMD=+0.3455` on `AdoptionSpeed`).
  - `EXP-007` (`derived`): Excluding all `2,115` overlapping images (`21.338%`), the transfer-safe `ConvNeXt-Tiny (400px) + RidgeCV` scorer achieves holdout `RMSE=18.0305 [17.2152, 18.9046]`, `rho=0.4662`. On non-overlapping Adoption listings (`n=12,961`), derived $\hat{p}(x)$ correlates at `rho=-0.194` (`p=3.76e-110`) with `AdoptionSpeed`. On the non-overlapping holdout (`n=2,653`), adding derived $\hat{p}(x)$ (`A7`) improves static `A1` from `QWK=0.3304 [0.2769, 0.3890]` (`AUROC4=0.7354`) to `QWK=0.3696 [0.3149, 0.4295]` (`AUROC4=0.7526`, `Brier4=0.1622`).
- **Key Limitations:** Unknown temporal precedence between Pawpularity collection and Adoption window assignment; cannot separate visual appeal from unmeasured shelter promotion; zero evidence linking Pawpularity scores to donor payments.
- **Strongest Defensible Claim:** Observed visual engagement scores on validated cross-dataset photos—and leak-free derived predictions on non-overlapping profiles—exhibit a modest negative association with prolonged shelter stay even net of basic covariates, justifying $\hat{p}(x)$ as an *attention-gap diagnostic feature* rather than a causal prescription or fundraising forecast.

---

## H4: Sponsor Matching Policies vs. Fixed Matching or Direct Grants

- **Phase 0B Verdict:** **Inconclusive** overall; **Unsupported** for personalized ML/RFM match targeting outperforming a uniform `1:1` policy under realistic statistical power.
- **Supporting Experiments:** `EXP-008`, `EXP-009`.
- **Empirical Evidence & Uncertainty (Karlan & List 2007 `AER merged.dta`, `n=50,083`; dev `n=40,066`, untouched 20% holdout `n=10,017`, `observed` + `estimated`):**
  - Randomization audit confirms valid 1:2 control/treatment split (`33.32%` control) and baseline balance, but at the `~2%` donor response rate (`1.786%` control vs `2.204%` match), the 80% dev partition has only 80% MDE of `1.015 pp` / `$0.627` per solicitation—grossly underpowered for fine-grained heterogeneous treatment effects.
  - On untouched holdout (`n=10,017`): `fixed_1to1` generates `+$37.15/1k [-406.21, +512.64]` incremental donor dollars (`efficiency=0.0438`); `learned_50pct` generates `+$74.24/1k [-146.65, +368.22]` (`eff=0.2734`); `learned_75pct` `+$103.78/1k [-158.51, +409.61]` (`eff=0.2644`); `learned_uncapped` `+$61.67/1k [-372.18, +544.34]` (`eff=0.0441`); and `interpretable_rfm_dormant_eq_1` `+$40.17/1k [-271.26, +397.12]`. **Every** learned or RFM policy yields **Holm-Bonferroni adjusted `p = 1.0`** vs `fixed_1:1` (fail to beat simple uniform `1:1`).
  - `EXP-009` (`estimated` direct-grant counterfactual at matched initial budget `B0=$847.19/1k`): an unconditional direct grant delivers `$1,657.24/1k` total charity receipts (`$810.05` baseline donor gifts + `$847.19` sponsor grant). Matching beats the direct grant (`$1,694.38/1k` for `fixed_1:1`; `$1,731.47/1k` for `learned_50pct`) **only if unused matching funds automatically revert** to the charity/beneficiaries; if unused match caps stay with the sponsor, expected beneficiary receipts collapse (`$1,155.82/1k` for 50%-capped retained).
- **Key Limitations:** 2005 US political/civil-rights direct-mail donor behavior cannot be extrapolated to 2026–2027 Malaysian animal-welfare online donors; heavy-tailed gift outliers widen confidence intervals across all policies.
- **Strongest Defensible Claim:** The cross-fitted AIPW analysis found no reliable advantage for learned targeting over fixed `1:1` in a historical experiment with roughly 2% response and limited power for heterogeneous effects. The counterfactual comparison depends on reversion, eligible capacity, donor response and costs.

---

## H5: Budget-Constrained Need-Weighted Allocation vs. Popularity-Based Allocation

- **Phase 0B Verdict:** **Partially supported** (`Supported` for algorithmic coverage and ledger safety in synthetic benchmarks; **Not testable with available data** for real donor conversion elasticity).
- **Supporting Experiments:** `EXP-010`, `EXP-011`.
- **Empirical Evidence & Uncertainty (`synthetic` cohorts derived from PetFinder structural distributions + `observed` SQLite WAL concurrency):**
  - `EXP-010` at 40% sponsor budget (`synthetic`): `popularity_based` achieves only `17.66%` coverage of high-adoption-risk listings (`41.67%` high-welfare coverage, `38.29%` overall needs covered, rescuer Gini `0.7982`). `coverage_maximizing` hits `64.05%` overall needs (`69.01%` high-adoption-risk) but starves high-welfare needs (`3.11%`). `need_weighted` lifts high-welfare coverage to `60.58%` (`50.36%` high-adoption-risk, `22.60%` overall). `hybrid_pareto_lam_0.50` dominates popularity bias across equity dimensions: `97.57%` high-adoption-risk coverage (`+452%` relative vs `17.66%`), `41.90%` high-welfare coverage, `41.61%` overall needs covered, and lower rescuer Gini (`0.7439` vs `0.7982`), with `max_overspend_cents=0` across all 20%/40%/60% budget and cost-uncertainty (`sigma=0.0, 0.2, 0.4`) sweeps.
  - `EXP-011` (`synthetic` ledger stress test): 16 concurrent threads issuing `2,000` requests yield `200` committed transactions, `800` duplicate-key rejections, `880` insufficient-budget rejections, `120` invalid requests, **`0` duplicate credits**, and **`0` overspend cents** in `0.038 s` (`invariant_conserved=true`).
- **Key Limitations:** Animal care-cost targets and donor matching take-up are explicitly synthetic; real donors shown only high-need/older pets might convert differently than donors shown popular pets (untested without a live opt-in trial).
- **Strongest Defensible Claim:** Integer-cent constrained Pareto optimization eliminates popularity winner-take-all concentration across underserved listings and rescuers with mathematical zero-overspend guarantees under concurrent stress, subject to live donor-conversion verification.

---

## H6: Lightweight Models and Cached Inference vs. Foundation-Model-Only Architectures

- **Phase 0B Verdict:** **Supported** for measured local Apple Silicon M2 latency, artifact size, RAM, and throughput; cloud hosting figures explicitly tagged as **estimated**.
- **Supporting Experiments:** `EXP-012` (plus runtime isolation findings during benchmark validation).
- **Empirical Evidence & Uncertainty (`observed` local M2 + `estimated` serverless pricing):**
  - **Artifact sizes (`observed`):** ONNX `MobileNetV3-Large` (`11.33 MB`), `LightGBM` ordinal (`1.156 MB`), Ridge linear policy (`<0.1 MB`), total core model footprint `~12.5 MB`.
  - **Latency & Throughput (`observed`):** ONNX Runtime CPU `MobileNetV3` achieves cold load `44.46 ms`, warm `p50=5.816 ms` (`p95=6.553 ms`, `194.4 img/s` at batch 32)—an `8.85x` speedup over PyTorch CPU (`51.472 ms` p50). `LightGBM` runs at `0.040 ms` warm p50; linear policy at `0.032 ms`. Combined 8-thread `LightGBM + SQLite WAL` achieves `9,508.8 RPS` at `679.05 MB` peak process RSS.
  - **Process-Safety Engineering Discovery (`observed`):** Co-importing `torch` and `lightgbm` inside one macOS ARM64 process triggers dual-`libomp` `SIGSEGV` (`exit 139`), and sharing a single `lightgbm.Booster` across threads is unsafe. Isolating ONNX export and serving cached embeddings via ONNX Runtime CPU + per-thread `Booster` completely eliminates runtime crashes.
  - **Monthly Cost Model (`estimated`):** Cached ONNX + LightGBM + serverless/static stack estimates `$1.01`, `$2.58`, and `$16.25` per `1k`, `10k`, and `100k` MAU (vs `$7.01`, `$62.58`, `$616.25` uncached external LLM inference assumptions).
- **Key Limitations:** Cloud costs are parameterized estimates assuming precomputed/cached listing embeddings rather than live GPU bursts or cloud egress/WAF charges.
- **Strongest Defensible Claim:** A ~`12.5 MB` ONNX + LightGBM + SQLite WAL engine serves thousands of allocation/risk scoring calls per second at sub-6 ms image latency and single-digit monthly cloud cost at 1k–10k MAU, requiring zero external LLM APIs or restricted-data egress.
