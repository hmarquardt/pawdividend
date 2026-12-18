# PawDividend — care, not popularity.

> **DRAFT for owner review.** This is the proposed root README when the repository becomes public at submission. It is not installed as the root `README.md` yet; the current developer README remains in place until the owner approves the public release.

**Open-source, simulation-only sponsor-matched fundraising software for animal welfare organizations.** Built for PetFinder.my *AI Fur Good* by Elastic Banana. PawDividend is not a fundraising operator, fiscal sponsor or payment processor, and it does not handle real money.

**Live simulation demo (no real payments): https://pawdividend.elasticbanana.com/**

## The problem in 15 seconds

Older, medical and plain-looking animals wait for a viral photo that never comes. Sponsors cannot see where their money lands; donors cannot verify a promised match. PawDividend makes one documented care need visible, lets a local sponsor double it with a capped 1:1 match, and shows every ringgit or dollar in an exportable ledger — with live fundraising locked off in this build.

## What a judge can see in 60 seconds

1. Open the live demo → give RM 50 to **Kopi's hind-limb fracture surgery** → the simulated receipt shows **Personal Gift** separately from **Sponsor Matched Separately**, watermarked “not valid for tax filing”.
2. Switch to **Sponsor** → preview the direct-grant counterfactual, then activate a capped pool with or without consent for unused funds.
3. Switch to **Shelter & Rescuer** → create a fictional animal (e.g. Harimau) → see the **documented-care rules signal** and the separate **advisory comparator**, labelled “Research comparison only: it never sets eligibility, priority or funding.”
4. Switch to **Operator** → approve the need (an unverified organisation is blocked), then see **Reconciliation PASS** across **MYR** and **USD**.
5. Open the **Research** tab → the allocation comparison, with its synthetic label.

## Where AI is — and where it deliberately is not

- **Funding decisions are rules + human approval.** Documented-care category, urgency and supporting evidence, reviewed by a charity operator. A donor’s gift is locked to one need; a sponsor’s match is capped at 1:1; unused pool funds move only with explicit sponsor consent; every posting reconciles in integer minor units.
- **AI is an advisory comparator only.** A small gradient-boosted tree trained on public-domain **City of Austin** shelter outcomes estimates absence of adoption within 30 days: **AUROC 0.7372, Brier 0.2050** on unseen 2021–2022 animals, beside prevalence and age/species baselines. It is exported to pure Python (~0.04 ms per animal, no GPU), reproduces LightGBM to 1.3×10⁻¹⁵, abstains on missing inputs, is **not** a Malaysian adoption probability, and never decides money.
- **The research record includes a negative result.** A donor-targeting analysis (Karlan–List 2007, n=10,017 holdout) found no learned policy beat uniform 1:1 (all Holm p = 1.0); donor-targeting ML was removed from the product. Phase 0B PetFinder.my findings are reported as historical snapshots with a stated limitation (SCI-01: no clean rerun is claimed).

## Evidence at a glance

| Check | Result |
|---|---|
| Live simulation demo | https://pawdividend.elasticbanana.com/ — `/api/health` 200, `live_fundraising_enabled: false` (verified 2026-12-18) |
| Production browser acceptance (public URL, Chromium) | **38/38** — desktop, returning visitor and mobile; receipt, reconciliation PASS and navigation verified |
| Live functional validation | **25/25** — personas, accounting, live-payment refusal (422), tax-toggle refusal (400), reconciliation, exports, isolation, 5 concurrent users |
| Atomic financial integrity | 12 fault-injection tests prove no partial postings; reconciliation re-derives every balance |
| Reproducible public notebook | `notebooks/phase_5a_competition_notebook.ipynb` — hash-checked public-domain CSVs, baselines, calibration/error review, 5 figures, rules walkthrough; locally executed: 0.7372 / 0.2050 (unseen) |
| Open-source adoption | MIT code, CC BY 4.0 docs; nine-part Adoption Toolkit + printable PDF in `doc/adoption-toolkit/` |
| Safety locks | `LIVE_FUNDRAISING_ENABLED = False`; `PAWDIVIDEND_LIVE_MODE=1` aborts startup; simulated receipts watermarked; no real payments |

## Try it and read it

- **Live demo (simulation only):** https://pawdividend.elasticbanana.com/
- **Repository:** [PUBLIC REPOSITORY URL — owner fills at submission]
- **Competition notebook:** [PUBLIC KAGGLE NOTEBOOK URL — owner fills at submission]
- **Competition write-up:** [WRITE-UP LINK — owner fills at submission]
- **Demo video (≤ 3 minutes):** [VIDEO URL — owner fills at submission]
- **Adoption Toolkit:** [`doc/adoption-toolkit/README.md`](doc/adoption-toolkit/README.md)
- **Advisory model card:** [`doc/advisory-model-card.md`](doc/advisory-model-card.md)

## What PawDividend is not

Not a commercial fundraising service; not a payment processor; not a registered charity; not a tax-receipt issuer; not a Malaysian adoption predictor. Every animal profile and image in the demo is fictional (AI-generated images are labelled). Live fundraising, real payments and official receipts are disabled by design and by database constraints. Any real deployment needs the operator’s own counsel, accountant, payment provider and the separate checklist in [`doc/live-operation-approval-checklist.md`](doc/live-operation-approval-checklist.md).

## Licence

Code MIT ([`LICENSE`](LICENSE)); documentation CC BY 4.0 ([`LICENSE-DOCS`](LICENSE-DOCS)). No PetFinder.my competition data, identifiers, images or weights trained on them are in this repository; excluded items and third-party dependencies are listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
