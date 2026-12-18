# PawDividend — care, not popularity: sponsor-matched pet-care fundraising that shows its arithmetic

*AI Fur Good write-up — Phase 5B editorial revision (2026-12-18). Limit 1,500 words. Links marked [owner fills at submission] are the only placeholders.*

## The problem

In Malaysia, an animal's chance can depend on whether its photo travels. A photogenic puppy is shared; an older dog, a plain-looking cat or a medical case waits at the back of the feed. Rescuers often work alone, without a fundraising team. Sponsors cannot see which bills their money paid, donors cannot verify a promised match, and the rescuer has little to show beyond a transfer screenshot.

PawDividend is an open-source, simulation-only fundraising workspace for a shelter, rescue collective or charity operator. Needs are reviewed and ordered by documented care — category, urgency and supporting evidence — not photo appeal. A sponsor can double a gift with a capped 1:1 match, and every simulated gift, match and grant is recorded in an exportable double-entry ledger.

## What PawDividend does — and what is simulated

A verified charity operator approves an itemised need; a sponsor commits a bounded match pool; a donor gives to one named need and sees exactly what will be matched. At close, matched amounts pay those needs; unspent funds return to the sponsor unless they explicitly consented to reversion, in which case grants go to other approved needs by documented welfare rules with an organisation-rotation penalty.

Everything here is simulated; no payment processor is called. Receipts are watermarked **SIMULATED PROTOTYPE ACKNOWLEDGMENT — NOT A REGISTERED DONATION AND INVALID FOR TAX FILING**, and the donor's acknowledgment separates the personal gift from the sponsor match. The app refuses live mode (`PAWDIVIDEND_LIVE_MODE=1` aborts), refuses a live payment adapter, and database constraints keep official and tax-deductible receipt flags at zero. Profiles are fictional; AI-generated animal images are labelled.

## Who pays, and how money reaches the rescuer

Three money lanes stay separate. (1) A donor's gift is restricted to the chosen need and never redirected to another animal or to software costs; independent rescuers participate only through a verified partner charity. (2) A sponsor's pool is committed budget: each gift consumes at most the stated cap (1:1 by default, per gift, in integer minor units); unused funds return to the sponsor or, with recorded pre-campaign consent, become grants to other approved needs. (3) An optional sponsor administration allowance is paid from the sponsor's own budget, never from restricted gifts. PawDividend is software, not a fiscal sponsor; the operator owns its fundraising registration, donor disclosures and receipts.

## What the research established — and how a negative result changed the design

Four research results shaped the product.

- **Donor-targeting ML did not earn its place.** On a randomised US direct-mail experiment (Karlan & List 2007; untouched holdout n=10,017), no learned or simple RFM policy beat uniform 1:1 matching; every Holm-Bonferroni adjusted p-value was 1.0 at a ~2% response rate. We removed donor-targeting ML.
- **Unused pools only help if they revert.** An estimated counterfactual returned $1,657 per 1,000 solicitations for a direct grant, $1,694 for fixed 1:1 and $1,731 for capped matching with full reversion — but only $1,156 if unused pools stay with the sponsor. That is why reversion is explicit, recorded sponsor consent.
- **Popularity is a weak signal.** On restricted PetFinder.my archives, pre-outcome traits and frozen image representations rank historical adoption difficulty above baselines (grouped holdout QWK 0.4150, Class-4 AUROC 0.7746); twelve handcrafted photo-quality flags failed to predict Pawpularity better than the mean. These are historical snapshots: Phase 0B adoption preprocessing was not strictly isolated from held-out feature distributions; the code path was fixed and no clean rerun is claimed.
- **Allocation rules matter.** In a synthetic 40%-budget simulation, documented-care allocation with reversion covered 97.57% of high-adoption-risk needs versus 17.66% for popularity-first ordering, with zero overspend — simulated, not a measured fundraising lift.

## Where AI provides real value — and where it must not

We made a deliberate split: money is allocated by documented-care rules and human operator approval, never by a model's guess about how adoptable an animal looks — a “cuteness” model would recreate the very bias the product exists to remove.

AI appears as an openly benchmarked advisory comparator. Trained on public-domain City of Austin Animal Center outcomes, it estimates whether an animal has no recorded adoption within 30 days from species, age in months and optional mixed-breed and stray-intake flags. Exported to plain JSON and scored in pure Python — about 0.04 ms per animal, no GPU or model server — it reaches **AUROC 0.7372** and **Brier 0.2050** on unseen 2021–2022 animals (forward window 0.7372 / 0.2042), beside a prevalence baseline and a simple age/species score. Deployment reproduces the tree scores to a max absolute difference of 1.3 × 10⁻¹⁵.

The interface labels it “Research comparison only: it never sets eligibility, priority or funding”, notes it is Austin, Texas comparison data not a Malaysian probability, and abstains when species or age is missing. Our public notebook reproduces it end to end from two hash-checked public-domain CSVs: baselines, logistic and tree models, bootstrap intervals, reliability and per-species error review, competing exits and limits. It also runs the funding rules on fictional inputs and asserts that adding a model score changes allocation not at all.

## Documented care, sponsor matching and equitable allocation

A need becomes visible only after operator approval; category and urgency set a documented-care score, and donors browse in that order. A sponsor's pool is capped per gift and limited by eligible states and categories. When consent allows reversion, unspent funds follow the same documented-care rules with an organisation-rotation penalty, so one group cannot absorb a pool. Every ringgit and dollar posts to the ledger — gifts restricted to a named need, matches from a named pool, balances re-derived from postings in integer minor units and reconciled across MYR and USD; corrections link to the original acknowledgment, and exports are CSV and JSON.

## Evidence that the demonstration works

The live simulation demo is at https://pawdividend.elasticbanana.com/. Production browser evidence passes **38/38** checks; live validation passes **25/25**, including live-payment refusal (422), tax-toggle refusal (400), reconciliation PASS and five concurrent users. Twelve fault-injection tests prove a failure at any write point leaves no partial postings. Each browser gets a disposable workspace behind a server-issued capability with admission caps.

## Operating cost per 1,000 active users

Inference is negligible: pure Python, about 0.04 ms per animal, no GPU or model server. Technical hosting is estimated at about $1.26 per month at 1,000 monthly active users; a judge-sized host $3–5 per month. The honest 1,000-active-user view includes human verification and support: with hypothetical gifts, volunteer-priced labour and payment fees, expected standalone cost is about $137 per month ($85 integrated into an existing charity) against an illustrative 5% sponsor allowance of $18 — a gap of $119 or $67. These are estimates for prospective operators, not a forecast; restricted gifts never pay for software.

## Practical adoption by charities and shelters

Code is MIT; documentation CC BY 4.0; restricted competition data, restricted weights and third-party datasets are excluded. A nine-part Adoption Toolkit covers deployment, sponsor outreach, a one-page operator marketing guide, campaign setup and launch readiness, with a printable PDF. A charity can self-host the container or use the Cloudflare Python Workers path. The operator owns its legal, tax and receipting position; PawDividend supplies software only.

## Limits and next steps

No real donation, sponsor or adoption outcome has been measured; nothing here claims the product raises more money or gets animals adopted faster. The comparator is a US municipal-shelter model that abstains on missing inputs and never decides money. Next: a Malaysian charity pilot with local data and consent, and pre-registered measurement of donor conversion and sponsor uptake.

## Try it

- Live simulation demo: https://pawdividend.elasticbanana.com/
- Code: [PUBLIC REPOSITORY URL — owner fills at submission]
- Notebook: [PUBLIC KAGGLE NOTEBOOK URL — owner fills at submission]
- Video: [VIDEO URL — owner fills at submission]
