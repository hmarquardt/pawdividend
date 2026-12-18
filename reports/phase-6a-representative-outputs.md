# Phase 6A — representative output examples (for owner review)

**Status:** illustrative outputs from the Phase 6A reproducible experiments. All figures are model estimates / simulations on external public data — **not Malaysian fundraising evidence** and not guarantees. Source artifacts: `artifacts/public/phase6a_sponsor_planning.json`, `artifacts/public/phase6a_care_runway.json`, `artifacts/public/phase6a_investigations.json`.

## 1. Candidate A — sponsor campaign planner (example audience and inputs)

**Inputs (illustrative, operator-chosen):** 1,000 donor profiles sampled (pre-treatment features only) from the frozen Karlan–List holdout; sponsor pool **US$800**, per-gift cap **US$50**, 1:1 match ratio; campaign funding target **US$1,500**; 2,000 Monte Carlo draws. Model fit on the dev split only; holdout used once for locked evaluation.

| Strategy | Expected donor contributions | Expected total to charity [95% interval] | Pool utilisation | Shortfall probability | Expected shortfall | Expected reversion grant |
|---|---:|---:|---:|---:|---:|---:|
| Direct grant (US$800) | $776 | **$1,576** [$1,176, $2,074] | n/a (grant) | **41.3%** | $60 | $0 |
| Capped 1:1, unused retained | $930 | **$1,578** [$846, $2,313] | **81.0%** | **42.6%** | $123 | $0 |
| Capped 1:1 + consent reversion | $930 | **$1,730** [$1,268, $2,335] | **81.0%** | **20.3%** | $24 | $152 |

*Baseline `arm_mean` model for comparison:* direct grant $1,611 (shortfall 35.4%); capped retained $1,603 (utilisation 80.3%, shortfall 41.7%); capped + reversion $1,761 (shortfall 19.8%, reversion $157).

**What changes a decision:** the planner makes the **unused-funds consent choice** concrete (shortfall probability ~43% → ~20% at this target) and shows how a $50 cap leaves ~19% of the pool unmatched (~$152 expected reversion), informing pool size, cap and consent settings. **Caveats:** historical 2005 US direct-mail donor behaviour; the donor-level model adds only a little over arm means (expected-amount MAE 1.58 vs 1.60 control; 1.87 vs 1.89 match on dev); holdout match-arm forecast over-predicted $917 vs observed $818 (baseline arm mean $966); intervals are wide ($515–$1,204 observed bootstrap for the 1:1 arm). Do not present as a Malaysian forecast.

## 2. Candidate B — care runway and fundraising target planner (example profiles)

**Inputs (illustrative, operator-supplied daily care cost):** RM 25/day; profile = species, age, mixed-breed, stray intake, condition. Model outputs are cumulative probabilities by day 84 from the weekly competing-risks model; expected days are restricted to the 84-day window. **All values are derived from Austin, Texas municipal shelter records — not a Malaysian care-duration estimate.**

| Illustrative profile | Adopted by 28/56/84 d | Transfer by 84 d | RTO by 84 d | Euth/other by 84 d | Still in care at 84 d | Expected days in care (model) | Species-age baseline expected days | Median / 80th pct days to exit | Expected cost at RM25/day | 80th-pct buffer target |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Young adult dog, mixed, stray, Normal, 30 mo | 30.1% / 36.9% / 40.1% | 18.4% | 33.0% | 1.4% | 7.1% | **21.5** | 19.4 | 7 / 35 d | **RM 539** | **RM 875** |
| Juvenile cat, mixed, stray, Normal, 8 mo | 43.2% / 55.7% / 60.3% | 28.9% | 5.2% | 0.8% | 4.9% | **24.5** | 16.7 | 14 / 42 d | **RM 611** | **RM 1,050** |
| Senior dog, mixed, injured, 96 mo | 15.9% / 23.7% / 28.2% | 24.1% | 25.6% | 10.6% | 11.4% | **27.0** | 16.7 | 14 / 49 d | **RM 675** | **RM 1,225** |

**What changes a decision:** the operator gets a **defensible starting target** for the need (expected cost plus a stated coverage buffer) instead of a guess; the senior injured dog profile receives a much higher target than the species-age baseline, while the juvenile cat is recognised as likely to exit faster. The operator can accept or edit the target; the estimate never sets eligibility, priority or automatic funding. **Caveats:** Austin municipal shelter ≠ Malaysian rescue; adoption at day 84 is under-predicted on average (47.7% predicted vs 54.0% observed forward; subgroup sanity 43.2% vs 49.1%); RTO is over-predicted in the example subgroup (30.7% vs 20.8%); restricted mean days over-predict by ~3.2 days overall (23.2 vs 20.0) and have episode MAE 18.15 vs 18.66 baseline. Treat as a planning estimate with intervals, not a promise.

## 3. Validation scorecard (summary)

| Experiment | Independent evaluation cohort | Key metric | Model | Baseline |
|---|---|---|---:|---:|
| A — donor response (holdout) | Frozen 10,017 donor holdout (untuned, evaluated once) | Control predicted vs observed per 1,000 | $799 vs $812 | $814 (arm mean) |
| A — donor response (holdout) | Same | 1:1 predicted vs observed per 1,000 | $917 vs $818 | $966 (arm mean) |
| A — donor response (dev OOF) | 5 dev folds | Give AUROC control / 1:1 | 0.732 / 0.676 | — |
| B — adoption at 84 d (forward 2021–22) | 22,508 episodes (complete 84 d) | Brier / AUROC | **0.2008 / 0.7605** | 0.2557 / 0.5779 (species × age AJ) |
| B — adoption at 84 d (unseen animals) | 21,619 episodes | Brier / AUROC | **0.2012 / 0.7589** | 0.2570 / 0.5701 |
| B — adoption at 28 d (forward) | same | Brier / AUROC | **0.1866 / 0.7800** | 0.2364 / 0.5905 |
| B — other exit by 84 d (forward) | same | Brier / AUROC | **0.1962 / 0.7516** | 0.2541 / 0.5524 |
| B — competing CIF mean at 84 d (forward) | same | Adoption / Transfer / RTO / Euth / Still | 47.7 / 27.1 / 15.3 / 3.7 / 6.2 % | 43.4 / 31.4 / 16.5 / 3.9 / 4.8 % (obs: 54.0 / 24.8 / 11.5 / 3.2 / 6.4) |

## 4. Product-decision verdict (one line each)

- **A — sponsor planner:** useful uncertainty/scenario calculator and makes consent reversion consequences concrete, but donor-level ML adds only marginal lift over simple arm means and relies on 2005 US direct-mail behaviour; weaker fit to the rubric's “ML solves a real part” emphasis.
- **B — care runway planner:** materially better validated adoption/competing-outcome model than the species-age baseline and changes a concrete operator input (the fundraising target / care-cost buffer); recommended enhancement, pending owner approval and the label/portrait correctness fixes.
