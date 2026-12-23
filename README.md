# PawDividend — care, not popularity.

> **Judge-facing root README — public release (Phase 6G, 2026-12-19).** Installed as the root `README.md` for this public repository; the engineering/developer README is preserved at [`DEVELOPER_README.md`](DEVELOPER_README.md). The GitHub repository is public; the Kaggle release dataset and competition notebook (version 1, status COMPLETE) are public on Kaggle; the live simulation demo is public.

**Open-source, simulation-only sponsor-matched fundraising software for animal welfare organizations.** Built for PetFinder.my *AI Fur Good* by Elastic Banana. PawDividend is not a fundraising operator, fiscal sponsor or payment processor, and it does not handle real money.

**Live simulation demo: https://pawdividend.elasticbanana.com/** · `/api/health` → `live_fundraising_enabled: false`

**The 60-second version:** open the live demo → give RM 50 to **Kopi (Fictional)** → read the receipt → switch to **Operator** and see **Reconciliation PASS** → open the **Rescuer** tab, create a fictional animal with a synthetic portrait, and use the **Care Runway Planner** to turn 14 days × your own RM 25.00/day into a RM 350.00 suggested target you can edit → open the final competition notebook `notebooks/pawdividend_competition_notebook.ipynb`: it retrains the Care Runway Planner from checksum-verified public data, validates it against baselines, and reproduces the shipped model exactly (36 cells, 8 figures, CPU-only).

## Why this exists

In Malaysia, an animal's chance often depends on whether its photo travels. A photogenic puppy is shared; an older dog, a plain-looking cat or a medical case waits at the back of the feed. Rescuers who take those cases often work alone, without a fundraising team. Sponsors cannot see which bills their money paid; donors cannot verify a promised match; and a rescuer has little to show beyond a transfer screenshot.

PawDividend makes one documented care need visible, lets a local sponsor match it with a **capped 1:1 match**, and shows every ringgit or dollar in an **exportable double-entry ledger**. Needs are approved and ordered by documented care — category, urgency and supporting evidence — not by photo appeal.

## What a judge can see in 60 seconds

1. **Donor:** open the live demo, give RM 50 to **Kopi (Fictional) — Hind-limb fracture stabilization surgery**; the simulated receipt shows **Personal Gift** separately from **Sponsor Matched Separately**, watermarked “not valid for tax filing”.
2. **Sponsor:** preview the **direct-grant counterfactual**, then see a capped pool with or without **consent** for unused funds.
3. **Rescuer:** create a fictional animal with a bundled synthetic portrait → see the corrected **advisory comparator** (“about 24% adopted within 30 days; research comparison only”) → use the **Care Runway Planner**: enter your own daily cost (e.g. RM 25.00), see `14 days × RM 25.00/day = RM 350.00`, accept or edit the target; set an input to Unknown and the planner withholds a model target, shows sensitivity, and offers manual budgeting (30 days × RM 25.00/day = RM 750.00).
4. **Operator:** approve the need (an unverified organisation is blocked), then see **Reconciliation PASS** across **MYR** and **USD**.
5. **Research tab:** the allocation comparison (clearly synthetic) and the care-runway methodology and limits card.

## What is real, what is simulated, and what is AI

| Layer | What it is |
|---|---|
| **Working product** | A deployed simulation at the live URL: donor, sponsor, rescuer, operator and research views; isolated disposable workspaces; simulated receipts; reconciliation; exports |
| **Simulated** | All money, payments and receipts. `LIVE_FUNDRAISING_ENABLED = False`; `PAWDIVIDEND_LIVE_MODE=1` aborts startup; live payment refused (422); official tax-receipt toggle refused (400); receipt flags constrained to zero |
| **AI (shipped): Care Runway Planner** | Weekly competing-risks model trained only on Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) records — 180,371 episodes; 84-day horizon; compact 336 KB pure-Python artifact (~2.4 ms/profile, no paid API). Internal chronological: adoption by 84 days **Brier 0.173 / AUROC 0.815**, duration error **16.9 days** vs a species × age baseline 0.232 / 0.576 / 21.7 days. External Sonoma 0.123 / 0.863; **Dallas 0.361 / 0.626 (adoption 4.1% predicted vs 39.6% observed)** — documented calibration limit. Operator supplies cost and accepts/edits/ignores the target; low-information profiles abstain; material missing-input sensitivity (>20%) requires manual selection; **never decides eligibility, ranking or funding** |
| **AI (secondary, research-only)** | Austin Animal Center 30-day comparator: **AUROC 0.7372, Brier 0.2050** on unseen 2021–2022 animals; now displays the adoption probability; pure Python ~0.04 ms/animal; abstains on missing inputs; **never decides money** |
| **Research-only models** | Phase 0B PetFinder.my adoption-difficulty/Pawpularity experiments and the Karlan–List donor-targeting analysis — reported as historical snapshots; restricted data is not public (SCI-01: no clean rerun claimed) |

**Where AI is — and where it deliberately is not.** Funding is decided by documented-care rules plus human operator approval. Donor gifts are restricted to one need; sponsor matches are capped at 1:1; unused pool funds move only with explicit sponsor consent; every posting reconciles in integer minor units. The Care Runway Planner turns a chosen quantile day estimate and the operator's own daily cost into a suggested fundraising target — the operator can accept, edit or ignore it. Low-information profiles abstain from a model target and offer manual budgeting; partially complete profiles require manual selection when plausible alternatives move the typical or conservative target by more than 20% (or a quantile is unreached within the 84-day horizon); unreached quantiles are never presented as an exit at day 84. The notebook asserts that adding any model score changes allocation not at all. A donor-targeting analysis found no reliable gain for learned targeting over uniform 1:1 (all Holm p = 1.0); donor-targeting ML was removed from the product.

## Evidence at a glance

| Check | Result |
|---|---|
| Live simulation demo | https://pawdividend.elasticbanana.com/ — `/api/health` 200, `live_fundraising_enabled: false` (re-verified 2026-12-23) |
| Production browser acceptance (public URL, Chromium) | **64/64** — fresh and returning desktop and mobile; corrected planner (target, sensitivity abstention, manual budgeting, stale invalidation), portrait intake, adoption label, target acceptance/editing, operator approval, sponsor-backed contribution and reconciliation PASS (re-verified 2026-12-23) |
| Live API acceptance on the deployed Worker | **43/43** — arithmetic parity with the local scorer, complete/partial/missing-input/horizon-limited cases, manual budgeting, portrait path, adoption label, currency and workspace isolation, reconciliation, live-payment refusal (422), tax-toggle refusal (400) (re-verified 2026-12-23) |
| Workerd runtime validation (local pywrangler + production) | **30/30 local** (incl. Durable Object SQLite export/restore) and **25/25 live** — personas, accounting, reconciliation, exports, isolation, 5 concurrent users (live re-verified 2026-12-23) |
| Repository test suite | **162 passed** (includes Playwright mobile/desktop E2E, release verifier, web-standards checks; run 2026-12-23) |
| Atomic financial integrity | **12 fault-injection tests** prove a failure at any write point leaves no partial postings |
| Final competition notebook | `notebooks/pawdividend_competition_notebook.ipynb` — 36 cells, 8 figures, 0 errors: trains the Care Runway release model from the checksum-verified snapshot `hmarquardt/pawdividend-care-runway-data-release` **v1.1.0** (privacy-sanitised raw columns, 16 files, 47.7 MB), validates against Aalen–Johansen baselines, exports compact trees and reproduces the deployed artifact exactly (max discrepancy 0.0); advisory comparator AUROC 0.7372 / Brier 0.2050; **executed on Kaggle** — public notebook `hmarquardt/pawdividend-competition-notebook-release` **version 1, status COMPLETE** (CPU, internet off; 69.2 s, 677 MB RSS, 16/16 checksums, 8 figures, 0 errors, metric discrepancy 0.0, pure-Python vs LightGBM parity 2.67e-08; [sync guide](doc/kaggle-sync-and-reproducibility-guide.md)) |
| Adoption toolkit | Nine-part operator toolkit + printable PDF in `doc/adoption-toolkit/` |

**Starting points in the repository:** [final write-up](reports/phase-5a-final-writeup.md) · [final competition notebook](notebooks/pawdividend_competition_notebook.ipynb) · [Kaggle sync guide](doc/kaggle-sync-and-reproducibility-guide.md) · [dataset provenance](research/phase6d-dataset-provenance.md) · [hypothesis register](research/hypothesis-register.md) · [care-runway model card](doc/care-runway-model-card.md) · [advisory model card](doc/advisory-model-card.md) · [Adoption Toolkit](doc/adoption-toolkit/README.md) · [review gate](reports/phase-5a-review-gate.md)

## Take it and adapt it

Code is **MIT**; documentation is **CC BY 4.0**. A charity can self-host the documented container or use the Cloudflare Python Workers path; the nine-part Adoption Toolkit covers deployment, sponsor outreach, a one-page operator marketing guide, campaign setup, launch readiness and a 15-minute daily routine. Independent rescuers participate through a verified partner charity. The operator owns its legal, tax and receipting position; Elastic Banana supplies software only.

## Try it and read it

- **Live demo (simulation only):** https://pawdividend.elasticbanana.com/
- **Repository:** https://github.com/hmarquardt/pawdividend
- **Competition notebook (Kaggle):** https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release
- **Competition dataset (Kaggle):** https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release
- **Competition write-up:** [reports/phase-5a-final-writeup.md](reports/phase-5a-final-writeup.md) (the Kaggle Writeup link is added when the single entry is submitted)
- **Demo video (2:55, ≤ 3 minutes):** https://youtu.be/YerEHjC2dlo
- **Official requirements reconciliation:** [research/phase-6f-official-requirements-reconciliation.md](research/phase-6f-official-requirements-reconciliation.md)
- **Submission-readiness closeout (2026-12-23):** [reports/phase-6h-submission-readiness-closeout.md](reports/phase-6h-submission-readiness-closeout.md)
- **Dataset privacy audit & licences:** [reports/phase-6f-dataset-privacy-audit.md](reports/phase-6f-dataset-privacy-audit.md) · [dataset provenance](research/phase6d-dataset-provenance.md)
- **Developer documentation:** [DEVELOPER_README.md](DEVELOPER_README.md)

## What PawDividend is not — and what we do not claim

Not a commercial fundraising service, payment processor, registered charity, fiscal sponsor or tax-receipt issuer; not a Malaysian adoption or care-cost predictor — the Care Runway Planner is a US multi-shelter planning prior with documented calibration limits. Every animal profile is fictional and AI-generated images are labelled. We do **not** claim the product raises more money, increases adoption or improves welfare outcomes — none of that has been measured. Any real deployment needs the operator’s own counsel, accountant, payment provider and the separate checklist in [`doc/live-operation-approval-checklist.md`](doc/live-operation-approval-checklist.md).

## Licence

Code MIT ([`LICENSE`](LICENSE)); documentation CC BY 4.0 ([`LICENSE-DOCS`](LICENSE-DOCS)). No PetFinder.my competition data, identifiers, images or weights trained on them are in this repository; excluded items and third-party dependencies are listed in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
