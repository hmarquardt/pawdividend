# Phase 6B — multi-shelter Care Runway release candidate: training, export and validation

**Date:** 2026-12-18 · **Status: predeployment acceptance gate.** Implementation and validation only: nothing deployed, no live fundraising, no PetFinder.my data, no paid runtime APIs. Artifacts: `artifacts/public/phase6b_release_candidate.json`, `artifacts/public/phase6b_ablation_and_temporal.json`, `artifacts/public/phase6b_planner_examples.json`.

## 1. Release candidate definition and licensing

**Release requirement 1 satisfied:** the release candidate trains only on shelters with established redistribution and derived-model rights.

| Shelter | Licence | Fit window (intake) | Episodes | Weekly rows |
|---|---|---|---:|---:|
| Austin, TX | Public domain | 2013-10-01 → 2019-12-31 | 107,088 | — |
| Long Beach, CA | CC BY 4.0 (attribution) | 2013-07-24 → 2023-12-31 | 32,632 | — |
| Louisville, KY | PDDL | 2022-01-01 → 2024-12-31 | 40,651 | — |
| **Total** | | | **180,371** | **576,667** |

- Same protocol as Phase 6A.1: weekly discrete-time multiclass competing-risks LightGBM (100 estimators × 5 classes, 15 leaves, lr 0.06, min child 200, seed 42); equal total weight per shelter; 84-day horizon; common intake-time features only; no names, prices, photos or post-intake fields.
- Exported to `src/pawdividend/models/care_runway_release_v1.json` as compact JSON trees: **336 KB** (vs 267 KB advisory comparator), **pure-Python scoring 2.38 ms/profile** for all 12 weekly steps, no LightGBM/ONNX runtime, no paid API. Pure-Python vs LightGBM parity: max |Δ probability| **2.1 × 10⁻⁸** over 300 evaluation profiles × 12 weeks.
- **Not used for training:** Sonoma (County Terms of Use, no explicit open licence) and Dallas (no licence field). Neither appears in `training_shelters`; the artifact asserts `external_domains_used_for_training: false` and `petfinder_weights_used: false`.

## 2. External evaluation domains — explicit disclosure

Sonoma (eval 2023-01-01→2025-06-30, n=5,942) and Dallas (eval 2024-01-01→2025-06-30, n=45,020) were used as **external evaluation domains only**. **Both were already examined in Phase 6A.1 and are examined again here; they are not prospectively untouched holdouts.** Dallas is an activity-based dataset with FOSTER/TREATMENT rows dropped and no age/sex fields.

Because the release training includes Long Beach fit (<2024) and Louisville fit (<2025), the release model's training data partially post-date each external evaluation start. Share of release training episodes whose intake falls after (external eval start − 84 days): **Sonoma 20.5%**, **Dallas 9.9%**. A **temporally aligned** variant (trained only on release-shelter episodes whose 84-day outcome window ended before the external evaluation start; 419,792 and 503,702 training episodes) is reported alongside. It performs almost identically (see §3).

## 3. Comparison: release candidate, five-shelter model and statistical baselines

**Internal chronological macro** (Austin 2021–22, Long Beach 2024–25, Louisville 2025–26H1):

| Model | Adoption Brier 84 d | AUROC 84 d | Duration MAE (d) | Duration bias (d) | Central-80 coverage | Target-80 coverage | Shortfall | Excess requested (d) | Pinball q80 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Release candidate** | **0.1735** | **0.8154** | **16.89** | **2.43** | **0.912** | **0.821** | **17.9%** | **16.95** | **6.97** |
| Five-shelter model | 0.1752 | 0.8131 | 17.22 | 2.50 | 0.914 | 0.824 | 17.6% | 17.25 | 6.95 |
| Pooled 3-shelter AJ baseline | 0.2316 | 0.5757 | 21.75 | 4.17 | 0.924 | 0.839 | 16.1% | 28.82 | 9.47 |
| Domain-local AJ baseline | 0.2283 | 0.5967 | 21.77 | 4.08 | 0.920 | 0.820 | 18.0% | 27.00 | 9.59 |

**External evaluation macro** (Sonoma + Dallas; previously examined):

| Model | Adoption Brier 84 d | AUROC 84 d | Duration MAE (d) | Duration bias (d) | Central-80 coverage | Target-80 coverage | Shortfall | Excess requested (d) | Pinball q80 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Release candidate** | **0.2417** | **0.7447** | 22.80 | 8.30 | 0.837 | 0.772 | 22.8% | 21.49 | 8.39 |
| Release candidate, temporally aligned | 0.2452 | 0.7458 | 22.40 | 7.24 | 0.823 | 0.745 | 25.5% | 19.26 | 8.57 |
| Five-shelter model (includes Sonoma/Dallas fit) | 0.1537 | 0.8099 | 15.37 | 1.80 | 0.905 | 0.811 | 18.9% | 14.40 | 6.00 |
| Pooled 3-shelter AJ baseline | 0.2206 | 0.6109 | 23.00 | 10.59 | 0.933 | 0.857 | 14.3% | 41.34 | 11.34 |
| Domain-local AJ baseline | 0.1971 | 0.6414 | 16.36 | 2.01 | 0.898 | 0.774 | 22.6% | 14.82 | 6.68 |

**Per external domain (release candidate):**

| Domain | Adoption Brier | AUROC | Predicted / observed adoption 84 d | Duration MAE | Bias (d) | Central-80 coverage | Target-80 coverage | Shortfall |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Sonoma | 0.1225 | 0.8630 | 25.9% / 23.0% | 20.43 | −1.86 | 0.857 | 0.703 | 29.8% |
| Dallas | **0.3610** | **0.6263** | **4.1% / 39.6%** | 25.16 | **+18.45** | 0.817 | 0.841 | 15.9% |

**Honest reading:** the release candidate is clearly better than both statistical baselines on the three training-distribution shelters (Brier 0.174 vs 0.232/0.228; AUROC 0.815 vs 0.576/0.597; MAE 16.9 vs 21.7 d; excess requested 17.0 vs 27–29 d) and close to the five-shelter model while using strictly fewer, redistributable sources. It transfers well to Sonoma (Brier 0.123 / AUROC 0.863) but **base-rate calibration fails on Dallas** (adoption 4.1% predicted vs 39.6% observed; duration bias +18.5 d) — Dallas is an activity-based shelter with different policy/definitions and no age/sex fields, and its own fit data were excluded from training by release requirement. The five-shelter model performs much better on Dallas only because Dallas is in its training data. **No universal transportability or Malaysian calibration is claimed.**

## 4. Feature missingness as an unintended shelter identifier

**Release requirement 4 findings.** Missingness is not missing at random across the three release shelters:

| Shelter | Age missing | Mixed-breed missing | Neutered missing | Condition unknown | Intake-type unknown |
|---|---:|---:|---:|---:|---:|
| Austin | 0.01% | 0.0% | 0.0% | 0.0% | 0.0% |
| Long Beach | 3.2% | **100%** | 0.0% | 0.0% | 0.0% |
| Louisville | **100%** | 0.0% | 0.0% | **100%** | 0.0% |

- A trivial rule (`mixed_missing → Long Beach; else age_missing → Louisville; else Austin`) identifies the shelter with **100% accuracy** (Austin 99.99%); a logistic classifier on the five missingness indicators also reaches 100%. There are only 5 distinct missingness signatures; 59.4% of episodes are in the all-present signature.
- The shipped scorer responds to missingness on an otherwise fixed profile (Dog 24 mo, mixed, neutered, Stray, Normal, RM 25/day): baseline adoption 84 d **34.6%**, expected 16.45 d, p80 21 d, suggested target RM 525. Forcing **age missing** → adoption 25.5% (−9.1 pp), expected 18.23 d; **mixed missing** → 38.8% (+4.2 pp), expected 24.75 d, p80 42 d, target **RM 1,050**; **neutered missing** → 43.2% (+8.6 pp); **condition unknown** → 28.9% (−5.7 pp), p80 35 d, target RM 875; **all optional unknown** → adoption 2.4% (−32.2 pp). Missingness is a proxy for shelter mix, not a causal effect.
- **Mitigation in product:** the planner exposes `input_completeness` (`complete` / `partial` / `low_information`) and an `input_quality_note` shown in the UI; low-information estimates tell the operator to supply inputs or use the conservative scenario / operator override.

### Reduced common-feature model

Features populated for all three release shelters: **species, neutered (+missing), intake type, week** (age is unavailable in Louisville, mixed in Long Beach, condition in Louisville).

| Model (internal chronological macro) | Adoption Brier 84 d | AUROC 84 d | Duration MAE | Target-80 coverage | Pinball q80 |
|---|---:|---:|---:|---:|---:|
| Full release candidate | 0.1735 | 0.8154 | 16.89 | 0.821 | 6.97 |
| **Reduced common-feature** | **0.2226** | **0.7004** | **19.38** | **0.799** | **8.04** |
| Pooled 3-shelter AJ baseline | 0.2316 | 0.5757 | 21.75 | 0.839 | 9.47 |

External (Sonoma + Dallas) reduced model: Brier 0.2413, AUROC **0.5523**, duration MAE 26.44 d, target-80 coverage 0.767, pinball q80 9.47. The reduced model is materially worse than the full model (especially external discrimination) but still beats the statistical baselines internally. **Recommendation:** keep the full model with the input-completeness warning rather than the reduced model, because the full model's internal and Sonoma performance is much stronger and the missingness risk is disclosed and mitigated in the UI; a reduced model remains a documented alternative if the owner prefers minimal missingness coupling.

### Robustness to missing inputs (full release model, pooled all-eval cohorts, LightGBM scoring)

| Input scenario | Adoption Brier 84 d | AUROC 84 d | Predicted / observed 84 d | Duration MAE | Central-80 | Target-80 | Pinball q80 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Observed inputs | 0.2578 | 0.6769 | 19.6% / 39.2% | 20.64 | 0.863 | 0.817 | 7.34 |
| Age missing forced | 0.3130 | 0.6528 | 11.8% | 21.08 | 0.827 | 0.789 | 7.93 |
| Mixed missing forced | 0.2850 | 0.6431 | 15.5% | 17.70 | 0.888 | 0.814 | 7.42 |
| Neutered missing forced | 0.2972 | 0.6378 | 12.8% | 22.30 | 0.830 | 0.794 | 8.12 |
| Condition unknown forced | 0.2831 | 0.6518 | 15.4% | 21.49 | 0.878 | 0.826 | 8.07 |
| Intake type unknown forced | 0.2532 | 0.6663 | 22.1% | 18.64 | 0.933 | 0.862 | 7.67 |
| All optional unknown | 0.3747 | **0.5086** | 2.3% / 39.2% | 16.56 | 0.863 | 0.762 | 7.71 |

Missing inputs degrade discrimination materially; with only species known the model is nearly uninformative (AUROC ≈ 0.51). The product must therefore show the input-quality note, and operators should treat low-information estimates as base-level planning only. Full values: `artifacts/public/phase6b_ablation_and_temporal.json`.

## 5. Target-specific quantile loss, shortfall, excess and subgroup calibration

**Release requirement 5.** Two different statistics are reported separately and must not be conflated:

- **Central 80% interval coverage** = share of observed durations inside the predicted [q10, q90] interval (nominal 80%; internal macro 0.912 — intervals are somewhat wide).
- **80th-percentile target coverage** = share of observed durations at or below the q80 planning target (nominal 80%; internal macro 0.821, i.e. shortfall 17.9%; external 0.772, shortfall 22.8%).

**Horizon truncation (Phase 6C wording correction).** All validation outcomes are restricted to 0–84 days: for animals still in care at day 84 the observed duration was capped at 84 days, and in the Phase 6B validation code a quantile not reached inside the horizon was evaluated at the 84-day cap (`qbounds` returned 84). Therefore 80th-percentile target coverage and the pinball losses above describe performance **on the restricted 0–84 day outcome only**; they do not measure exit after day 84. The shipped Phase 6C scorer now distinguishes a reached quantile from an unreached one (`reached_within_horizon`) and never reports an unreached quantile as an exit at day 84.

**Target-specific quantile loss (pinball loss, restricted 0–84 day outcomes, internal macro):** q10 3.50, q25 5.39, q50 7.17, q75 7.36, q80 **6.97**, q90 4.80. External macro: q10 4.45, q25 10.11, q50 10.89, q75 9.29, q80 **8.39**, q90 5.75. Baselines (internal): pooled3 AJ q80 9.47, domain-local AJ 9.59. Excess requested days: release **16.95** vs pooled3 AJ 28.82 / domain-local 27.00. Full values: `artifacts/public/phase6b_release_candidate.json` (`quantile_loss`, `target_80`, `quantile_coverage`).

**Subgroup calibration (release candidate, internal):**

| Shelter | Species | n | Adoption pred / obs 84 d | AUROC | Duration bias (d) | Target-80 coverage |
|---|---|---:|---:|---:|---:|---:|
| Austin | Dog | 12,718 | 43.7% / 50.3% | 0.698 | −1.01 | 0.753 |
| Austin | Cat | 9,798 | 35.9% / 58.9% | 0.794 | +0.82 | 0.786 |
| Long Beach | Dog | 3,700 | 27.7% / 36.2% | 0.846 | +1.87 | 0.813 |
| Long Beach | Cat | 5,662 | 24.5% / 26.0% | 0.904 | +4.79 | 0.889 |
| Louisville | Dog | 10,254 | 31.2% / 35.3% | 0.769 | +3.76 | 0.856 |
| Louisville | Cat | 9,457 | 21.6% / 26.0% | 0.856 | +3.98 | 0.814 |

**External subgroup calibration (release candidate):** Sonoma Dog adoption 24.6% / 15.1% (bias −0.2 d); Sonoma Cat 28.4% / 37.1% (bias −4.8 d); **Dallas Dog 5.0% / 40.7% (bias +10.6 d)**; **Dallas Cat 1.9% / 37.1% (bias +36.3 d, MAE 40.6 d)**. Subgroup calibration is weak to poor in the most different external domain; report this rather than hiding it behind macro averages.

## 6. Temporal alignment of leave-one-shelter-out experiments

**Release requirement 6.** The Phase 6A.1 LOSO experiments trained pooled models on other shelters' fit periods, which in several folds include years later than the held-out evaluation window. For example, a held-out Austin eval window starting 2021-01-01 had **55.4%** of its other-shelter training episodes after the 84-day cutoff; Sonoma 21.2%; Long Beach 7.4%; Louisville 0.0%; Dallas 8.8%. **Those Phase 6A.1 LOSO results must not be portrayed as prospective historical forecasting.**

We re-ran LOSO with a **temporally aligned** variant: training episodes from other shelters whose 84-day outcome window ended before the held-out evaluation start.

| LOSO macro | Misaligned (Phase 6A.1 protocol) | Temporally aligned |
|---|---:|---:|
| Adoption Brier 84 d | 0.2746 | 0.2735 |
| Adoption AUROC 84 d | 0.7088 | 0.7081 |
| Duration MAE (d) | 18.97 | 19.05 |
| Duration bias (d) | +1.13 | +0.93 |
| Central-80 coverage | 0.848 | 0.836 |
| Target-80 coverage | 0.750 | 0.747 |
| Shortfall rate | 25.0% | 25.3% |
| Pinball q80 | 8.98 | 8.99 |

Per-shelter aligned AUROC: Austin 0.587 (misaligned 0.605), Sonoma 0.888 (0.890), Long Beach 0.840 (0.841), Louisville 0.634 (identical; cutoff after all training data), Dallas 0.592 (0.573). The alignment correction barely changes pooled findings, which is itself informative — but the reporting label is corrected and the misaligned numbers are no longer described as prospective.

## 7. New-jurisdiction behaviour, cost and reproducibility

- **New jurisdictions (including Malaysia):** the API and UI always return `evidence_type: estimated`, `planning_estimate: true`, `funding_coupling: none`, `operator_override_allowed: true`, the US-shelter disclaimer and the cross-jurisdiction note. The UI offers a **conservative scenario** (90th-percentile target) and an explicit **"Use suggested target"** button; the operator may type any target (stored verbatim — verified by regression test). No Malaysian calibration, coverage probability or guaranteed fundraising coverage is promised or implied.
- **Artifact/inference cost:** 336 KB JSON, 2.38 ms/profile pure Python (no paid API, no third-party runtime); total model export/training script runtime ~30 s; ablations ~96 s.
- **Reproducibility:** `scripts/58_phase6b_release_candidate.py` (training, export, parity, internal/external validation), `scripts/59_phase6b_ablations_temporal.py` (missingness, reduced model, robustness, aligned LOSO), `scripts/60_phase6b_planner_examples.py` (representative outputs). All deterministic (seed 42). Raw data local-only (gitignored); no row-level records in the artifact.
- **Product implementation (Care Runway Planner):** `src/pawdividend/care_runway.py` pure-Python scorer, `POST /api/research/care-runway` (workspace-session scoped, validates species/scenario/cost/currency), UI planning panel inside the need form (prefills species from the linked animal; operator supplies daily cost; suggested target applied only by explicit button click; `input_completeness` warning shown). Financial controls untouched; a regression test confirms the planner leaves reconciliation unchanged and the need target is stored verbatim.
- **Both defect fixes delivered:** (1) advisory label inversion — `adopted_within_30d_probability` exposed, UI prints adoption probability, band labels say "non-adoption", the Phase 6A strict xfail converted to a passing regression; (2) Worker portrait HTTP 400 — static bundled allowlist (`BUNDLED_DEMO_PORTRAITS`) replaces the filesystem glob, Worker-style regression test posts a bundled portrait with the local demo directory absent (HTTP 200) and rejects an invalid name (HTTP 400).

## 8. Limitations

- Only US municipal/county shelters; no Malaysian/SEA data or local calibration; Dallas shows severe base-rate and duration-bias limits.
- Previously examined external domains (Sonoma, Dallas) are not prospectively untouched holdouts; Dallas results should be treated as a stress test.
- Missingness is a near-perfect shelter identifier; the full model responds to it (documented, UI warning, reduced-model alternative evaluated).
- 84-day horizon; durations right-censored; daily cost operator-supplied and not validated.
- Subgroup calibration varies (Austin cat adoption under-predicted; Dallas cat duration bias +36 d).
- The suggested target is a planning buffer only; it is not a guarantee of fundraising coverage and never affects eligibility, priority, ranking or funding.
