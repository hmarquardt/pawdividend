# Phase 6B — representative Care Runway Planner outputs

**Artifact:** `src/pawdividend/models/care_runway_release_v1.json` · **Source:** `scripts/60_phase6b_planner_examples.py` → `artifacts/public/phase6b_planner_examples.json`

These are outputs of the shipped pure-Python scorer. Daily care cost **RM 25/day (2,500 cents)** is **illustrative and operator-supplied** — it is not Malaysian cost evidence. All values are **planning estimates from US public shelter data (Austin, Long Beach, Louisville)**, not Malaysian predictions, not guarantees of fundraising coverage, and never used for eligibility, priority, ranking or funding.

| Profile (inputs) | Adoption 28 d / 84 d | Any other exit by 84 d | Expected days | Median / 80th / 90th pct days | Expected cost | Typical target (80th pct) | Conservative target (90th pct) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Young adult dog — 30 mo, mixed, neutered, stray, normal | 17.0% / 21.3% | 75.8% | 13.51 | 7 / 14 / 28 | RM 337.73 | RM 350 | RM 700 |
| Juvenile cat — 8 mo, mixed, neutered, stray, normal | 30.7% / 39.1% | 58.3% | 17.22 | 7 / 21 / 42 | RM 430.43 | RM 525 | RM 1,050 |
| Senior injured dog — 96 mo, mixed, neutered, stray, injured | 12.8% / 19.0% | 73.9% | 19.53 | 7 / 28 / 63 | RM 488.19 | RM 700 | RM 1,575 |
| Owner-surrender sick cat — 60 mo, not mixed, not neutered, owner surrender, sick/medical | 8.7% / 14.5% | 80.2% | 16.93 | 7 / 21 / 49 | RM 423.18 | RM 525 | RM 1,225 |
| Dog with only species known (all optional inputs unknown) | 1.8% / 2.4% | 94.6% | 16.08 | 7 / 21 / 35 | RM 402.11 | RM 525 | RM 875 |

**Reading notes**

- **Expected cost** = expected days × operator daily cost; **suggested target** = chosen scenario's day estimate × daily cost rounded to the nearest whole currency unit (minimum 100 cents). For the last profile the planner flags `input_completeness: low_information` and instructs the operator to supply inputs or use the conservative scenario/override.
- **Central 80% interval vs 80th-percentile target are different statistics.** The central 80% interval is the 10th-to-90th percentile range of predicted days; the 80th-percentile target is a single buffer day estimate. In validation, central-80 interval coverage was ~0.91 internally (intervals somewhat wide), while 80th-percentile target coverage was ~0.82 internally (shortfall ~18%) and ~0.77 externally (shortfall ~23%) — neither is a guarantee.
- **Operator override is always available:** the UI applies a suggested target only after an explicit button click, and the need submission stores the operator-supplied `target_cents` verbatim (regression test `test_planning_suggestion_is_operator_editable_and_never_overwrites_need_target`).
- **Honest uncertainty:** subgroup calibration varies and Dallas external evaluation showed severe under-prediction of adoption (4.1% vs 39.6%) and duration bias (+18.5 days). For a new jurisdiction use the conservative scenario or an operator override and revalidate with local data.
