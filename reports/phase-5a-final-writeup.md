# PawDividend — care, not popularity: sponsor-matched pet-care fundraising that shows its arithmetic

*AI Fur Good competition write-up (final draft, Phase 5A). Target: ≤ 1,500 words. Links marked [owner fills at submission] are the only placeholders.*

## The problem we chose

In Malaysia, a rescuer with an injured animal often waits for luck: a striking photo, a viral share, a stranger's mood. Older dogs, plain-looking cats and medical cases sit at the back of the feed. Sponsors who want to help cannot see where their money lands; donors cannot tell whether a promised match is real; and the rescuer who does the work has no clean way to show that RM 650 became a clinic bill rather than a vague promise.

PawDividend is our answer: an open-source, simulation-only fundraising workspace for one shelter, rescue collective or charity operator. It is deliberately not a commercial fundraising service. A verified charity operator approves an itemised, documented need; a sponsor commits a capped 1:1 match pool; a donor gives to one named need and sees exactly what will be matched; unused sponsor funds return to the sponsor or, only with explicit pre-campaign consent, become grants to other approved needs. Every movement is posted to a double-entry ledger and reconciled. Live fundraising, real payments and official tax receipts are locked and disabled in this build.

## Who pays, and how money reaches the rescuer

There are three separate money lanes and the software keeps them apart.

1. **A donor's gift** is restricted to the need they chose. It is never redirected to another animal or to software costs. Independent rescuers can only participate through a verified partner charity, which is what lets the platform refuse to move money to an unverified recipient.
2. **A sponsor's match pool** is committed budget. Each gift consumes at most the stated cap (1:1 by default, per gift, in integer minor units). At campaign close the operator settles: matched amounts go to the needs they matched, held amounts release, and any unspent pool returns to the sponsor unless the sponsor ticked explicit reversion consent before the campaign opened. Where consent exists, unspent funds become grants chosen by documented welfare rules with an organisation-rotation penalty.
3. **An optional sponsor administration allowance** is paid from the sponsor's own budget, never from restricted gifts. It is a separate commercial arrangement between sponsor and operator. PawDividend is software, not a fiscal sponsor; the operator owns its fundraising registration, donor disclosures and receipts.

## What is simulated

Everything in this build. No payment processor is called. Receipts are watermarked **SIMULATED PROTOTYPE ACKNOWLEDGMENT — NOT A REGISTERED DONATION AND INVALID FOR TAX FILING**, and the donor's acknowledgment keeps the personal gift separate from the sponsor match. The application refuses to start in live mode (`PAWDIVIDEND_LIVE_MODE=1` aborts), a live payment adapter is refused, and database constraints keep official and tax-deductible receipt flags at zero. The animal portraits and hero image are AI-generated images of fictional animals, labelled on screen; the profiles are fictional.

## Research findings that shaped the product

We ran the research before choosing the mechanism, and one honest negative result changed the design. On a randomised US direct-mail experiment (Karlan & List 2007; untouched holdout n=10,017), no learned or simple RFM policy beat a uniform 1:1 match for targeting donors — every Holm-Bonferroni adjusted p-value was 1.0, at a ~2% response rate that the data could not resolve finer. We therefore put **no donor-targeting machine learning in the product**. A separate counterfactual (estimated) showed why unused sponsor pools matter: at matched budget, a direct grant returns $1,657 per 1,000 solicitations, fixed 1:1 returns $1,694, and capped matching with full reversion returns $1,731 — but a capped match whose unused pool stays with the sponsor returns only $1,156. That finding is why reversion is an explicit, pre-campaign consent, not a hidden default.

Other research findings are reported as historical snapshots from the restricted PetFinder.my archives, not recomputed here: pre-outcome animal traits and frozen image representations rank historical adoption difficulty above baselines (grouped holdout QWK 0.4150, Class-4 AUROC 0.7746), while twelve handcrafted photo-quality flags failed to predict Pawpularity better than the mean. A limitation is stated plainly: Phase 0B adoption preprocessing was not strictly isolated from held-out feature distributions; the code path was fixed and covered by a synthetic invariance test, but no clean rerun is claimed.

## Where AI is — and deliberately is not

Where money goes is decided by documented-care rules and human operator approval, never by a model's guess about how adoptable an animal looks. AI appears as a small, openly benchmarked advisory comparator: given species and age in months (plus optional mixed-breed and stray-intake flags), a gradient-boosted tree trained on public-domain City of Austin Animal Center outcomes estimates absence of recorded adoption within 30 days. It is exported to plain JSON and scored in pure Python — about 0.04 ms per animal, no GPU, no model server, no LightGBM/ONNX/Torch import at runtime. On unseen 2021–2022 animals it reaches AUROC 0.7372 and Brier 0.2050 (forward window 0.7372 / 0.2042), with a prevalence baseline and a transparent age/species score shown beside it; the app reproduces the tree scores to a maximum absolute difference of 1.3 × 10⁻¹⁵.

The interface labels it "Research comparison only: it never sets eligibility, priority or funding", notes that it is Austin, Texas comparison data rather than a Malaysian probability, and abstains when species or age is missing. Our public notebook (`notebooks/phase_5a_competition_notebook.ipynb`) reproduces the comparator end to end from two hash-checked public-domain CSVs, with visual validation, calibration and per-species error review, competing-exit counts and stated limits. The notebook also shows the actual funding rules on fictional inputs and asserts that adding a model score changes the allocation not at all. In simulation, documented-care allocation with reversion covered 97.57% of high-adoption-risk needs at a 40% budget cap versus 17.66% for popularity-first ordering — a synthetic result, not a measured fundraising lift.

## Financial accountability and abuse resistance

Every workspace is isolated behind a server-issued capability with admission limits (three sessions per client, six creations per minute, 30-minute expiry) and default-deny hosts. Each financial operation runs in one all-or-nothing transaction; twelve fault-injection tests prove that a failure at any write point leaves the workspace fingerprint and reconciliation unchanged. Reconciliation re-derives every balance from postings in integer minor units, one currency per organisation/need/campaign; corrections link to the original acknowledgment; exports are available as CSV and JSON. Production browser evidence on the public demo passes 38/38 checks, and live functional validation passes 25/25, including live-payment refusal (HTTP 422), tax-toggle refusal (HTTP 400) and reconciliation PASS across MYR and USD.

## Operating cost per 1,000 active users

Inference is negligible: the comparator adds about 0.04 ms per animal in pure Python. The application is one process with disposable SQLite workspaces (or one Cloudflare Durable Object per workspace), no GPU and no database service; the live demo runs on Cloudflare Python Workers. Technical hosting is estimated at about $1.26 per month at 1,000 monthly active users in the Phase 1 model; a judge-sized host estimate is $3–5 per month. The honest 1,000-active-user figure includes human verification and support: assuming hypothetical gifts, volunteer-priced labour and payment fees, the expected standalone cost is about $137 per month ($85 when integrated into an existing charity), against an illustrative 5% sponsor administration allowance of $18 — an explicit gap of $119 or $67. Those operating economics are estimates for prospective operators, not a forecast, and restricted gifts never pay for software.

## Open-source adoption

Code is offered under MIT and documentation under CC BY 4.0, with restricted competition data, restricted weights and third-party datasets excluded. The repository includes a nine-part Adoption Toolkit (deployment quickstart, marketing playbook, sponsor pitch sheet, economics guide, launch checklist, campaign starter kit, one-page operator marketing guide, outreach suggestions, operator implementation guide) and a printable PDF. A charity can deploy the standalone container or the documented Cloudflare path; the included release verifier hashes runtime files and scans for restricted identifiers and secrets before publication.

## Limitations and what we would do next

No real donation, sponsor or adoption outcome was measured; nothing here claims the product raises more money or gets animals adopted faster. The comparator is a US municipal-shelter model that abstains on missing inputs and never decides money. Next: a Malaysian charity pilot with local data and local consent, a pre-registered measurement of donor conversion and sponsor uptake, and replacing the comparator only when local evidence exists.

## Try it

- Live simulation demo: https://pawdividend.elasticbanana.com/
- Code: [PUBLIC REPOSITORY URL — owner fills at submission]
- Notebook: [PUBLIC KAGGLE NOTEBOOK URL — owner fills at submission]
- Video: [VIDEO URL — owner fills at submission]
