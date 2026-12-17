# The AI in PawDividend — plain-language explanation for judges

## What the product does, and what the AI does inside it

PawDividend is a simulated fundraising workspace. A shelter or rescuer registers a fictional animal and an itemised funding need; a charity operator reviews it against documented-care rules; a sponsor can commit a capped 1:1 match pool; a donor gives toward one need; unused sponsor funds can be converted (only with the sponsor's prior consent) into grants to other approved needs; every movement is recorded in a double-entry ledger and reconciled.

**Which decisions use rules, and which use a model**

| Decision | Mechanism | Why |
|---|---|---|
| Whether a need can be funded | Documented-care rules (`eligibility.py`, `intelligence.py`) | Money must not depend on a statistical guess about an animal's appeal |
| How needs are ordered for donors | Documented welfare score, then human approval | Same reason |
| How unused sponsor funds are reallocated | Documented Pareto-eligibility rules with sponsor consent | Same reason |
| *Advisory comparison only*: how likely an animal of this species/age is to be adopted within 30 days in **Austin, Texas** | Gradient-boosted tree ensemble exported to pure-Python JSON (`advisory.py`, `austin_advisory_adoption_30d.json`) | Shows where the product *could* use a predictive model without letting it decide funding |

Whenever an animal profile is created, the UI shows the comparator's band and a 30-day estimate with the sentence: *"Research comparison only: it never sets eligibility, priority or funding."* It abstains (falls back to the rules-only view) when species or age is missing.

## The advisory comparator's numbers

Trained once by `scripts/26_train_advisory_adoption_model.py` on the public **City of Austin Animal Center** outcome data (no PetFinder.my data, no restricted competition weights).

| Metric | Forward-time split | Unseen-animal (2023–2025) split |
|---|---|---|
| AUROC | 0.7372 | 0.7372 |
| Brier score | 0.2042 | 0.2050 |
| Median scoring time in pure Python | 0.038 ms per animal | |

**What the numbers mean** — AUROC 0.74 means that, for a randomly chosen animal adopted within 30 days and one not adopted, the model ranks the adopted one higher about 74% of the time. Brier 0.20 is the mean squared difference between the predicted and actual outcome (0 = perfect, 0.25 = always guessing 50%).

**Baselines** (see `artifacts/public/phase2c_advisory_model_benchmark.json`): the model is compared with the base rate (always predict the overall adoption frequency) and a simple species/age rule. Those baselines are what make 0.74 meaningful — it is a modest but real improvement, not a magic number.

## Limitations we state up front

1. **Different country.** It is trained on Austin, Texas shelter outcomes. It is *not* a Malaysian adoption probability and is not presented as one.
2. **Three inputs only.** Species, age in months, and optionally mixed-breed and stray-intake flags. Anything else is ignored, and missing species/age makes it abstain.
3. **Calibration is approximate.** Probabilities are recalibrated from out-of-fold predictions; expect ordinary drift whenever the shelter population changes.
4. **It never touches money.** Eligibility, ordering, matching and reversion are deterministic rules under human approval.
5. **The mapping to PetFinder.my is unproven.** The comparator is a demonstration that the architecture can host a model cleanly; the deployed value today is the rules-based allocation, a transparent ledger and fraud/isolation controls.

## Scientific claims we make in the submission

- Phase 0B competition experiments (adoption-speed prediction, Pawpularity) are reported as **historical snapshots exactly as produced**.
- **SCI-01 (Phase 2D decision):** we do **not** claim the Phase 0B adoption preprocessing was strictly isolated from held-out feature distributions. The code path was fixed after the audit and is covered by a synthetic invariance test, but the restricted PetFinder.my dataset is not present in this repository and no fresh comparison run was produced. Every document and the write-up state this rather than implying a clean rerun.
- No claim is made that the rules engine or the comparator *raised* adoption, donations or fundraising revenue; those are not measurable in a sandbox.

## Cost, in plain words

The advisory comparator is pure-Python, about 0.04 ms per animal, no GPU, no separate model server. The application is one small process; estimated hosting for a judge-sized demo is roughly US$3–5 per month (`doc/hosting-recommendation.md`). The economic model is illustrative and driven by the operator's own cost inputs (`research/phase-2c-fundraising-economics.md`), not a promise.

## One-sentence judge summary

> PawDividend puts AI where it is useful and keeps it away from where it is dangerous: a small, openly benchmarked, abstaining adoption comparator advises, while documented-care rules, human review and a reconciled ledger decide where the money goes.
