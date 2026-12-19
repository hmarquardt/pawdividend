# Copy-ready Kaggle write-up text (Phase 6G public release)

**How to use:** in Kaggle open the competition → **Writeups → New Writeup**. Use the suggested title below as the Writeup **title**, then paste everything between the BEGIN and END markers as the body. The only placeholder is the video URL (fill it after the YouTube upload). Word count of the body is under the 1,500-word limit (the full file including the title and revision note is 1,461 words by `wc -w`).

**Suggested Writeup title:** `PawDividend — care, not popularity: sponsor-matched pet-care fundraising that shows its arithmetic`

**Links already live:** live demo https://pawdividend.elasticbanana.com/ · repository https://github.com/hmarquardt/pawdividend · notebook https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release · dataset https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release

--- BEGIN WRITE-UP BODY ---

## The problem

In Malaysia, an animal's chance can depend on whether its photo travels. A photogenic puppy is shared; an older dog, a plain-looking cat or a medical case waits at the back of the feed. Rescuers work alone and cannot easily answer: how long might this animal need care, and what should I ask for? Sponsors cannot see which bills were paid, donors cannot verify a match, and the rescuer has little to show beyond a screenshot.

PawDividend is an open-source, simulation-only fundraising workspace for a shelter, rescue collective or charity operator. Needs are ordered by documented care — category, urgency and evidence — not photo appeal. A sponsor can double a gift with a capped 1:1 match, every simulated gift, match and grant posts to an exportable ledger, and a care-duration model helps set a defensible starting target.

## What PawDividend does — and what is simulated

A verified charity operator approves an itemised need; a sponsor commits a bounded match pool; a donor gives to one named need and sees what will be matched. At close, matched amounts pay those needs; unspent funds return to the sponsor unless consent allows reversion grants to other approved needs.

Everything is simulated; no payment processor is called. Receipts are watermarked **SIMULATED PROTOTYPE ACKNOWLEDGMENT — NOT A REGISTERED DONATION AND INVALID FOR TAX FILING** and separate the personal gift from the sponsor match. Live mode and live adapters are refused; database constraints keep official and tax-deductible receipt flags at zero. Profiles are fictional; AI images are labelled.

## Who pays, and how money reaches the rescuer

Three lanes stay separate. (1) A donor's gift is restricted to the chosen need, never redirected to another animal or to software; independent rescuers participate only through a verified partner charity. (2) A sponsor's pool is committed budget: each gift uses at most the per-gift cap (1:1 by default, integer minor units); unused funds return to the sponsor or, with recorded consent, become grants to approved needs. (3) An optional sponsor administration allowance comes from the sponsor's own budget, never restricted gifts. PawDividend is software, not a fiscal sponsor: operators own their registration, disclosures and receipts.

## What the research established — and how negative results changed the design

- **Donor-targeting ML did not earn its place.** On a randomised US direct-mail experiment (Karlan & List 2007; holdout n=10,017), no learned or RFM policy beat uniform 1:1 matching (all Holm-adjusted p-values 1.0 at ~2% response). We removed donor-targeting ML.
- **Unused pools only help if they revert.** An estimated counterfactual returned $1,657 per 1,000 solicitations for a direct grant, $1,694 for fixed 1:1 and $1,731 with full reversion — but $1,156 if unused pools stay with the sponsor. Reversion needs explicit, recorded consent.
- **Popularity is a weak signal.** Historical traits and frozen image representations ranked adoption difficulty above baselines; twelve photo-quality flags failed to predict popularity. A “cuteness” ranker would recreate that bias.
- **Allocation rules matter.** A synthetic 40%-budget simulation covered 97.57% of high-adoption-risk needs with documented-care allocation and reversion versus 17.66% for popularity-first ordering (zero overspend; simulated, not measured).

## Where AI provides real value — and where it must not

Money is allocated by documented-care rules and human approval, never by a model's guess about how adoptable an animal looks; no model sets eligibility, priority, ranking, matching or funding.

The shipped machine-learning contribution is the **Care Runway Planner**. A rescuer answers a few intake questions and types their own daily care cost; the planner returns adoption and competing-exit probabilities, expected days in care, median and 80th/90th-percentile day buffers, and a suggested target the operator can accept, edit or ignore. It trains only on redistribution-established records: Austin (public domain), Long Beach (CC BY 4.0), Louisville (PDDL) — 180,371 dog and cat episodes. Sonoma and Dallas were never training data; they were previously examined external evaluation domains, not untouched holdouts.

The model is a weekly discrete-time competing-risks gradient-boosted tree ensemble over an **84-day horizon**, exported as compact JSON and scored in pure Python: 336 KB, about 2.4 ms per profile, no GPU or paid API; scores match LightGBM to 2.1 × 10⁻⁸. On chronological held-out windows in the training shelters it reaches **Brier 0.173 and AUROC 0.815** for adoption by 84 days and **16.9 days** duration error, against a species × age Aalen–Johansen baseline at 0.232 / 0.576 / 21.7 days. On external Sonoma it held (0.123 / 0.863); on Dallas it did not: adoption predicted 4.1% against 39.6% observed, with +18.5 days duration bias. We report that as a calibration limit.

Low-information profiles abstain from a model target and offer manual budgeting (operator-selected care days × daily cost). Partially complete profiles are screened for sensitivity; when plausible alternatives move the typical or conservative target by more than 20%, or a quantile is unreached, manual target selection is required. Unknown inputs are never silently imputed. An unreached quantile is shown as not reached, never as an exit at day 84; expected days are restricted to the 84-day horizon; a transfer is not assumed to end all care obligations; and the estimate is from intake, not remaining care time. The rescuer sees the arithmetic — “14 days × RM 25.00/day = RM 350.00” — with cost separated from the model estimate, and changing the animal, currency, daily cost or inputs invalidates a stale recommendation.

The Austin advisory comparator is a secondary research-only comparator (30-day non-adoption, AUROC 0.7372 / Brier 0.2050; displays the adoption probability; abstains on missing species or age); our final competition notebook retrains the care-runway model from the checksum-verified public snapshot (v1.1.0, privacy-sanitised raw columns), reproduces both models, and asserts that adding any model score changes the funding rules not at all. The same notebook ran end to end on Kaggle’s CPU tier with internet disabled — public release notebook version 1 COMPLETE in 69.2 s: 8 figures, 0 errors, 16/16 checksums verified, metric discrepancy 0.0000, identical retrained model.

## Documented care, sponsor matching and equitable allocation

A need is visible only after operator approval; category and urgency set a documented-care score. A sponsor's pool is capped per gift and limited by eligible states and categories; with consent, unspent funds follow the same rules with an organisation-rotation penalty. Every ringgit and dollar posts to the ledger — gifts restricted to a named need, matches from a named pool, balances re-derived from postings in integer minor units and reconciled across MYR and USD; exports are CSV and JSON.

## Evidence that the demonstration works

The live simulation demo is at https://pawdividend.elasticbanana.com/. Production browser acceptance passed **64/64** across fresh and returning desktop and mobile sessions: the corrected planner (recommended target, sensitivity abstention, manual budgeting, stale invalidation), portrait intake, adoption label, target acceptance and editing, operator approval, sponsor-backed contribution and reconciliation PASS. Live API acceptance passed **43/43** on the deployed Worker — arithmetic parity, horizon-limited, missing-input and portrait cases, currency and workspace isolation, live-payment refusal (422), tax-toggle refusal (400) — with workerd validation **25/25** and **159 passing tests**.

## Operating cost per 1,000 active users

Inference is negligible: pure Python, about 0.04 ms per advisory comparison and 2.4 ms per care-runway profile, no GPU or server. Hosting is estimated near $1.26 per month at 1,000 monthly active users ($3–5 judge-sized). Including verification and support, expected standalone cost is about $137 per month ($85 integrated) against an illustrative 5% sponsor allowance of $18. These are estimates; restricted gifts never pay for software.

## Practical adoption by charities and shelters

Code is MIT; documentation CC BY 4.0. The public dataset carries only openly licensed, privacy-sanitised columns — Austin (public domain), Long Beach (CC BY 4.0, attributed), Louisville (PDDL) and Karlan–List (CC0); PetFinder.my competition records, restricted weights and non-redistributable shelter records are excluded. A nine-part Adoption Toolkit covers deployment, sponsor outreach, an operator guide, campaign setup and launch readiness. Operators own their legal, tax and receipting position; PawDividend supplies software only.

## Limits and next steps

No real donation, sponsor or adoption outcome has been measured; nothing claims higher donations, faster adoptions or improved welfare. The Care Runway Planner is a US multi-shelter planning prior, not Malaysian validation: Dallas showed base-rate failure, missingness is a near-perfect shelter fingerprint (handled by abstention, sensitivity screening and operator control). Next: a Malaysian charity pilot with local data and consent, local recalibration and pre-registered measurement.

## Try it

- Live simulation demo: https://pawdividend.elasticbanana.com/
- Code: https://github.com/hmarquardt/pawdividend
- Competition notebook: https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release
- Competition dataset: https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release
- Video (2:55): [VIDEO URL — owner fills after YouTube upload]

--- END WRITE-UP BODY ---
