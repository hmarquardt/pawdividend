# PawDividend — care, not popularity.

> **DRAFT for owner review (Phase 5B editorial revision, 2026-12-18).** This is the proposed root README when the repository becomes public at submission. It is not installed as the root `README.md` yet; the developer README remains in place until the owner approves the public release.

**Open-source, simulation-only sponsor-matched fundraising software for animal welfare organizations.** Built for PetFinder.my *AI Fur Good* by Elastic Banana. PawDividend is not a fundraising operator, fiscal sponsor or payment processor, and it does not handle real money.

**Live simulation demo: https://pawdividend.elasticbanana.com/** · `/api/health` → `live_fundraising_enabled: false`

**The 60-second version:** open the live demo → give RM 50 to **Kopi (Fictional)** → read the receipt → switch to **Operator** and see **Reconciliation PASS** → open `notebooks/phase_5a_competition_notebook.ipynb` for the three-layer separation: research-only findings, advisory comparator, and the actual funding rules.

## Why this exists

In Malaysia, an animal's chance often depends on whether its photo travels. A photogenic puppy is shared; an older dog, a plain-looking cat or a medical case waits at the back of the feed. Rescuers who take those cases often work alone, without a fundraising team. Sponsors cannot see which bills their money paid; donors cannot verify a promised match; and a rescuer has little to show beyond a transfer screenshot.

PawDividend makes one documented care need visible, lets a local sponsor match it with a **capped 1:1 match**, and shows every ringgit or dollar in an **exportable double-entry ledger**. Needs are approved and ordered by documented care — category, urgency and supporting evidence — not by photo appeal.

## What a judge can see in 60 seconds

1. **Donor:** open the live demo, give RM 50 to **Kopi (Fictional) — Hind-limb fracture stabilization surgery**; the simulated receipt shows **Personal Gift** separately from **Sponsor Matched Separately**, watermarked “not valid for tax filing”.
2. **Sponsor:** preview the **direct-grant counterfactual**, then see a capped pool with or without **consent** for unused funds.
3. **Rescuer:** create a fictional animal (e.g. Harimau) → see the **documented-care rules signal** beside the separate **advisory comparator**, labelled “Research comparison only: it never sets eligibility, priority or funding.”
4. **Operator:** approve the need (an unverified organisation is blocked), then see **Reconciliation PASS** across **MYR** and **USD**.
5. **Research tab:** the allocation comparison, clearly marked synthetic.

## What is real, what is simulated, and what is AI

| Layer | What it is |
|---|---|
| **Working product** | A deployed simulation at the live URL: donor, sponsor, rescuer, operator and research views; isolated disposable workspaces; simulated receipts; reconciliation; exports |
| **Simulated** | All money, payments and receipts. `LIVE_FUNDRAISING_ENABLED = False`; `PAWDIVIDEND_LIVE_MODE=1` aborts startup; live payment refused (422); official tax-receipt toggle refused (400); receipt flags constrained to zero |
| **AI (advisory only)** | A small Austin Animal Center comparator: **AUROC 0.7372, Brier 0.2050** on unseen 2021–2022 animals, beside prevalence and age/species baselines; pure Python ~0.04 ms/animal; abstains on missing inputs; **never decides money** |
| **Research-only models** | Phase 0B PetFinder.my adoption-difficulty/Pawpularity experiments and the Karlan–List donor-targeting analysis — reported as historical snapshots; restricted data is not public (SCI-01: no clean rerun claimed) |

**Where AI is — and where it deliberately is not.** Funding is decided by documented-care rules plus human operator approval. Donor gifts are restricted to one need; sponsor matches are capped at 1:1; unused pool funds move only with explicit sponsor consent; every posting reconciles in integer minor units. The advisory comparator shows where a validated open-data model can inform without controlling the money, and the notebook asserts that adding a model score changes allocation not at all. A donor-targeting analysis found no reliable gain for learned targeting over uniform 1:1 (all Holm p = 1.0); donor-targeting ML was removed from the product.

## Evidence at a glance

| Check | Result |
|---|---|
| Live simulation demo | https://pawdividend.elasticbanana.com/ — `/api/health` 200, `live_fundraising_enabled: false` (verified 2026-12-18) |
| Production browser acceptance (public URL, Chromium) | **38/38** — desktop, returning visitor and mobile; receipt, reconciliation PASS and navigation verified |
| Live functional validation | **25/25** — personas, accounting, live-payment refusal (422), tax-toggle refusal (400), reconciliation, exports, isolation, 5 concurrent users |
| Repository test suite | **134 passed** |
| Atomic financial integrity | **12 fault-injection tests** prove a failure at any write point leaves no partial postings |
| Reproducible public notebook | `notebooks/phase_5a_competition_notebook.ipynb` — hash-checked public-domain CSVs, baselines, calibration/error review, 5 figures, rules walkthrough; **AUROC 0.7372 / Brier 0.2050** (unseen) |
| Adoption toolkit | Nine-part operator toolkit + printable PDF in `doc/adoption-toolkit/` |

**Starting points in the repository:** [final write-up](reports/phase-5a-final-writeup.md) · [hypothesis register](research/hypothesis-register.md) · [advisory model card](doc/advisory-model-card.md) · [Adoption Toolkit](doc/adoption-toolkit/README.md) · [review gate](reports/phase-5a-review-gate.md)

## Take it and adapt it

Code is **MIT**; documentation is **CC BY 4.0**. A charity can self-host the documented container or use the Cloudflare Python Workers path; the nine-part Adoption Toolkit covers deployment, sponsor outreach, a one-page operator marketing guide, campaign setup, launch readiness and a 15-minute daily routine. Independent rescuers participate through a verified partner charity. The operator owns its legal, tax and receipting position; Elastic Banana supplies software only.

## Try it and read it

- **Live demo (simulation only):** https://pawdividend.elasticbanana.com/
- **Repository:** [PUBLIC REPOSITORY URL — owner fills at submission]
- **Competition notebook:** [PUBLIC KAGGLE NOTEBOOK URL — owner fills at submission]
- **Competition write-up:** [WRITE-UP LINK — owner fills at submission]
- **Demo video (≤ 3 minutes):** [VIDEO URL — owner fills at submission]

## What PawDividend is not — and what we do not claim

Not a commercial fundraising service, payment processor, registered charity, fiscal sponsor or tax-receipt issuer; not a Malaysian adoption predictor. Every animal profile is fictional and AI-generated images are labelled. We do **not** claim the product raises more money, increases adoption or improves welfare outcomes — none of that has been measured. Any real deployment needs the operator’s own counsel, accountant, payment provider and the separate checklist in [`doc/live-operation-approval-checklist.md`](doc/live-operation-approval-checklist.md).

## Licence

Code MIT ([`LICENSE`](LICENSE)); documentation CC BY 4.0 ([`LICENSE-DOCS`](LICENSE-DOCS)). No PetFinder.my competition data, identifiers, images or weights trained on them are in this repository; excluded items and third-party dependencies are listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
