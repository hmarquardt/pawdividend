# Model card — Care Runway Planner (multi-shelter planning estimate)

**Artifact:** `src/pawdividend/models/care_runway_release_v1.json` (~336 KB, pure-Python scoring) · **Schema:** `pawdividend.care_runway.v1` · **Trained:** Phase 6B (`scripts/58_phase6b_release_candidate.py`)

## Intended use

An **operator planning estimate** inside the need-submission flow. The operator supplies the daily care cost; the planner reports adoption and competing-exit probabilities, expected days in care, a median and 80th/90th-percentile day estimate, and a **suggested fundraising target** that the operator may accept, edit or override. It never approves, denies, ranks, matches or funds anything.

## Out-of-scope use (explicitly)

- Any eligibility, approval, prioritisation, ranking, matching or funding decision.
- A Malaysian or Southeast Asian adoption, care-cost or fundraising prediction; no local calibration is claimed.
- A guarantee of fundraising coverage or of future care duration.
- Any deployment in a new jurisdiction without local revalidation, conservative scenario selection and operator review.
- Individual animal welfare judgements.

## Model

- Discrete-time weekly multiclass competing-risks gradient-boosted trees (LightGBM protocol, 100 estimators × 5 classes, 15 leaves, learning rate 0.06, min child samples 200, seed 42), exported as compact JSON trees and scored by a pure-Python tree walker. Parity vs LightGBM: max |Δ probability| **2.1 × 10⁻⁸** across 300 evaluation profiles × 12 weeks.
- Runtime: pure Python standard library only; **~2.4 ms per profile** for all 12 weekly steps; no LightGBM, ONNX Runtime, Torch or paid API; no PetFinder.my weights.
- Classes: no event, Adoption, Transfer/Other exit, Return to owner, Euthanasia/Died. Horizon: 12 weekly bins = **84 days**; durations beyond day 84 are right-censored.
- Features (15 + week): species, log age, squared log age, age missing, mixed-breed + missing, neutered + missing, intake type (Stray/Owner_Surrender/Other), intake condition (Normal/Injured/Sick_or_Medical/Other). No names, locations, fees, photos or post-intake fields.

## Training data (release requirement: redistribution-established sources only)

| Shelter | Licence | Fit window | Episodes |
|---|---|---|---:|
| City of Austin, TX (Animal Center) | Public domain | Intakes < 2020-01-01 | 107,088 |
| City of Long Beach, CA (Animal Care Services) | CC BY 4.0 (attribution) | Intakes < 2024-01-01 | 32,632 |
| Louisville Metro, KY (Animal Services) | PDDL | Intakes < 2025-01-01 | 40,651 |

**Total 180,371 episodes / 576,667 weekly person-period rows; equal total weight per shelter.** Sonoma County (Terms of Use, no explicit open licence) and Dallas (no licence field) were **not used for training**; they were used only as external evaluation domains where terms permit. No PetFinder.my data, no restricted weights, no row-level data, no competition data.

## Evaluation

- **External evaluation domains:** Sonoma County and Dallas. Both were **already examined in Phase 6A.1** (and again in Phase 6B); they are **previously examined external domains, not prospectively untouched holdouts**. Dallas is activity-based with no age/sex fields.
- **Comparators:** five-shelter model (includes Sonoma and Dallas fit periods); pooled 3-shelter Aalen–Johansen species × age baseline; domain-local Aalen–Johansen baseline (requires local history).
- **Internal chronological macro** (Austin 2021–22, Long Beach 2024–25, Louisville 2025–26H1): adoption 84 d Brier **0.1735** / AUROC **0.8154** vs pooled3 AJ 0.2316 / 0.5757; duration MAE **16.9 days** vs 21.7; central-80% interval coverage **0.912**; 80th-percentile target coverage **0.821** (shortfall 17.9%); q80 pinball loss **6.97** vs 9.47.
- **External evaluation macro** (Sonoma + Dallas): adoption Brier **0.2417** / AUROC **0.7447** vs pooled3 AJ 0.2206 / 0.6109; duration MAE 22.8 days; target coverage 0.772 (shortfall 22.8%). **Per domain:** Sonoma Brier 0.1225 / AUROC 0.863; **Dallas Brier 0.3610 / AUROC 0.6263 with adoption under-predicted at 4.1% vs 39.6% observed** — cross-domain base-rate calibration fails for a very different, activity-based shelter. This is a documented limitation, not a universal transportability claim.
- **Two different coverage statistics** (do not conflate): central 80% interval coverage = share of observed durations inside q10–q90; 80th-percentile target coverage = share of observed durations at or below q80. Both are reported separately in `artifacts/public/phase6b_release_candidate.json`.
- **Horizon truncation:** all reported coverage and pinball-loss figures are restricted to the 0–84 day outcome (observed durations right-censored/capped at day 84; unreached quantiles evaluated at the 84-day cap in the Phase 6B validation code). They do not describe exit after day 84. In the shipped Phase 6C implementation, unreached quantiles are reported as `reached_within_horizon: false` with `days: null` and are never presented as an exit at day 84; low-information profiles abstain from a model-generated target and offer manual budgeting (operator-selected care days × daily cost); partially complete profiles are screened for material sensitivity to missing inputs and require manual target selection when plausible alternatives change the typical or conservative target by more than 20% (or an alternative quantile is unreached).
- Full results, subgroup calibration, missingness ablations and temporal-alignment checks: `reports/phase-6b-release-candidate-report.md`, `artifacts/public/phase6b_release_candidate.json`, `artifacts/public/phase6b_ablation_and_temporal.json`.

## Limitations and uncertainty

- Only US municipal/county shelters; no Malaysian or Southeast Asian data; US base rates are not Malaysian base rates.
- Feature availability differs by shelter. Missingness patterns are nearly perfectly shelter-identifying in the training data (rule accuracy 1.0); the model responds to missingness. Provide inputs; treat low-input estimates as low-information and prefer the conservative scenario or an operator override.
- Adoption and care-duration levels are only moderately calibrated (Austin adoption under-predicted; Dallas strongly under-predicted).
- 84-day horizon only; later outcomes are censored.
- Daily care cost is operator-supplied; cost is not modelled or validated.
- Phase 6A.1 leave-one-shelter-out training used other shelters' later years in several folds; Phase 6B reports a temporally aligned variant and does not portray the Phase 6A.1 LOSO results as prospective historical forecasting.

## Safeguards

- Deliberately separated from `IntelligenceService` (documented welfare rules) and `AdoptionOutcomeComparator`; the welfare score for the same profile does not change with planner inputs.
- The suggested target is a **suggestion only**: `target_is_suggestion_only: true`, `operator_override_allowed: true`, `funding_coupling: none`. The need submission stores the operator-supplied target verbatim.
- Missing or corrupt artifact degrades to a documented rules-based fallback message rather than an error.
- UI labels the estimate as US-shelter-based, not a Malaysian prediction, not a guarantee of fundraising coverage, and shows an input-completeness warning when optional inputs are unknown.

## Phase 6D — reproducible competition notebook (2026-12-18)

The final notebook `notebooks/pawdividend_competition_notebook.ipynb` retrains this release model from the versioned Kaggle snapshot `hmarquardt/pawdividend-care-runway-data-release` `v1.1.0` (Austin + Long Beach + Louisville only; checksum-verified), reproduces the internal chronological metrics exactly (max discrepancy 0.0), reproduces this deployed artifact to 0.0 max |Δ probability| and shows the same planner decisions; see `artifacts/public/phase6d_notebook_execution.json`, `doc/kaggle-sync-and-reproducibility-guide.md` and `reports/phase-6d-findings.md`. Kaggle-hosted execution completed (private notebook **version 2**, status COMPLETE; CPU, internet off; 60.9 s, 694.9 MB peak RSS; snapshot v1.1.0): 16/16 checksums verified, metrics identical (max discrepancy 0.0), 8 figures, 0 errors, 12/12 evidence checks — `artifacts/public/phase6d_kaggle_execution.json`.

## Phase 6C — shipped uncertainty handling and verification (2026-12-18)

**Deployed:** commit `06cb9ab6c484a8d4030ed6ca9aebc3491c77f227` (Cloudflare Worker version `46c42184-68da-4a84-a653-13061a4f4e60`), live at https://pawdividend.elasticbanana.com/.

- **Low-information profiles (3+ optional inputs unknown)** abstain from an actionable ML-generated target: `target_decision: manual_required`, `suggested_target_cents: null`, `typical_target_cents: null`, `conservative_target_cents: null`, with `abstention_reason` and a manual budgeting block (`operator-selected care days × daily cost`, computed with the operator's integer-cent cost; the API accepts optional `manual_care_days`).
- **Partially complete profiles (1–2 unknown)** are screened by enumerating plausible values for the missing inputs alongside the as-reported unknown encoding (robustness, **not imputation**; unknown inputs are echoed as `null`, never stored as fabricated characteristics). If the typical or conservative target spans more than **20%** around its midpoint, or an alternative quantile is unreached, `target_decision: manual_required` and no target is recommended; otherwise a suggestion is shown with the sensitivity range.
- **Quantile reach semantics:** every quantile reports `{days, reached_within_horizon}`. An unreached quantile is `days: null` and is never presented as an exit at day 84; selecting the conservative scenario on a profile whose p90 is unreached yields `manual_required` with a not-reached explanation.
- **Horizon and interpretation:** `expected_days` is the restricted mean survival time to 84 days (`expected_days_restricted_to_horizon: true`); `interpretation_notes` state that expected days are horizon-restricted, that a transfer exit does not necessarily end care obligations, and that the model estimates duration from intake — not remaining care time.
- **Operator control:** daily care cost is operator-supplied and converted from normal currency units in the UI (integer cents internally); the formula is shown in the interface; changing the linked animal, currency, daily cost or model inputs invalidates a stale recommendation; accepted targets are editable and are stored verbatim by the need endpoint.
- **Verification on the deployed Worker:** 43/43 live acceptance checks (local workerd 43/43), including pure-Python vs Worker arithmetic parity across complete/partial/missing/horizon-limited profiles, manual budgeting, portrait selection through the Worker ASSETS architecture, corrected adoption probability label, currency and workspace isolation, live-payment refusal (422), tax-toggle refusal (400) and reconciliation PASS. Local workerd runtime validation 30/30; live workerd validation 25/25; production browser acceptance 64/64 across fresh and returning desktop and mobile sessions (`artifacts/public/phase6c_*`).
