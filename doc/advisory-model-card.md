# Model card — Austin 30-day adoption-outcome comparator

**Artifact:** `src/pawdividend/models/austin_advisory_adoption_30d.json` (267 KB, pure-Python scoring) · **Schema:** `pawdividend.advisory.austin_30d.v1` · **Trained:** Phase 2C ('scripts/26_train_advisory_adoption_model.py')

## Intended use

A **research comparator** shown inside the PawDividend sandbox to demonstrate that a validated open-data model can be integrated responsibly. It is advisory: it never approves, denies, ranks or funds a need.

## Out-of-scope use (explicitly)

- Any eligibility, approval or funding decision.
- Any Malaysian, shelter-wide or rescue-population probability claim.
- Any individual-animal welfare judgement.
- Any deployment where the population differs from a US municipal open-admission shelter without revalidation.

## Model

- Gradient-boosted binary trees (LightGBM, 60 trees, 9 leaves, fixed protocol hyperparameters) with a Platt logistic calibration; exported as JSON and scored with a 20-line pure-Python tree walker (verified equal to LightGBM raw scores: max |Δ| = 1.3 × 10⁻¹⁵ on 2,500 calibration rows).
- **No** LightGBM, ONNX Runtime or Torch import at runtime; no PetFinder.my weights; source data is City of Austin public domain.
- Features (9): species indicator, log age, squared log age, interaction, age missing, mixed-breed indicator, breed missing, stray-intake indicator, intake-type missing. No names, no location, no care/fee fields.
- **Target:** absence of a recorded adoption at the City of Austin Animal Center within 30 days of intake. Transfers, return to owner and euthanasia are competing outcomes inside the negative label; episodes with unclear or insufficient follow-up are excluded from binary metrics.

## Training and evaluation

| Stage | Data | Rows |
|---|---|---:|
| Fit | Austin dogs/cats with a complete 30-day window, intake before 2020-01-01 | 105,901 |
| Platt calibration | 2020 intakes | 8,288 |
| Frozen evaluation (not used for fitting or tuning) | 2021–2022 intakes, known labels | 21,788 forward / 20,916 unseen-animal |

The frozen evaluation cohort was visible to earlier development fits; there is **no** prospectively untouched external test. The 2023–2025 holdout artifact was not used.

### Reported performance on the exact deployed artifact

| Cohort | AUROC | Brier | Reference |
|---|---:|---:|---|
| Forward 2021–22 | 0.7372 | 0.2042 | Independently reproduced LightGBM: 0.7372 / 0.2042 |
| Unseen animals 2021–22 | 0.7372 | 0.2050 | 0.7372 / 0.2050 |

Calibration in 2020: mean predicted 0.6981 vs observed 0.6981. Runtime latency ≈0.038 ms per animal (p95 0.047 ms) on a laptop CPU. Evidence: `artifacts/public/phase2c_advisory_model_benchmark.json`.

## Limitations and uncertainty

- One US municipal shelter; municipal open-admission intake is not a Malaysian rescue listing.
- Competing exits (transfer/return/euthanasia) are inside the label, so "higher" does not mean "harder to adopt" in a welfare sense.
- Age and species are required; missing values trigger abstention rather than imputation.
- The 2020 calibration cohort is the only calibration reference; drift beyond 2020 is unmeasured.
- Bands are the 25th/75th percentiles of the 2020 predicted distribution (lower < 0.5779, higher ≥ 0.8335).

## Ethos and safeguards

- Phase 6B corrected the intake label direction: `comparator_probability` is P(no recorded adoption within 30 days); the response now also exposes `adopted_within_30d_probability` and the UI prints the adoption probability. Band labels say "non-adoption" explicitly.
- The model is deliberately separated from `IntelligenceService.evaluate_documented_welfare_need`, which is a transparent rules function with no fitted parameters and is what actually orders needs.
- The UI labels the comparator as an Austin research signal and repeats "not a Malaysian adoption probability".
- A missing or corrupt artifact degrades to a rules-based fallback message rather than an error.
- Tuning against the frozen 2021–22 evaluation cohort is prohibited; the artifact records `evaluation_cohorts_used_for_fitting: false` and `holdout_2023_2025_used: false`.
