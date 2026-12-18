# Phase 5A — research history and implementation against the judging rubric

**Date:** 2026-12-18 · **Status:** Phase 5A strategy review for owner decision. Feature development is frozen (Phase 4.1 closed); nothing here changes production code.

**Rubric caveat.** The official Evaluation page has not been saved (see `research/phase-5a-competition-requirements.md`). The weights below come from the organizer announcement transcription and two non-authoritative trackers that agree on the weights: **Data Science & Modeling 30 · Impact & Viability 30 · Functionality & UX 20 · Operating Cost & Margin 10 · Write-up & Video 10**, each rated on a 0–4 scale, with a video screening stage before technical review. Treat the wording as provisional until the official page is saved.

## 1. What was reviewed

| Phase | Artifacts | What it contributes to the rubric |
|---|---|---|
| Phase 0A | `research/external-data-register.md`, `reports/data-quality-report.md`, `reports/cross-dataset-linkage-report.md` | Public-domain datasets, data quality, leakage-aware linkage |
| Phase 0B | `research/hypothesis-register.md`, `reports/mechanism-decision.md`, `reports/phase-0b-findings.md`, `artifacts/public/{adoption_experiments,pawpularity_experiments,causal_fundraising,allocation_sim,efficiency_benchmarks}.json` | H1–H6 empirical findings; the negative result that removed donor-targeting ML; reversion economics |
| Phase 1 | `reports/phase-1-findings.md`, `doc/product-definition.md`, `doc/financial-invariants.md`, `doc/regulatory-compliance.md` | Working sandbox, double-entry ledger, receipts/privacy, stress tests, multi-regime allocation |
| Phase 2A → 2B-R | `reports/phase-2a-independent-audit.md`, `reports/phase-2br-independent-reverification.md`, `reports/phase-2br-readiness-scorecard.md` | Independent audit (40/100 at the time), remediation, adversarial reverification |
| Phase 2C | `reports/phase-2c-findings.md`, `reports/phase-2c-release-approval-packet.md`, `research/phase-2c-fundraising-economics.md`, `reports/deployable-model-review.md` | Advisory comparator, release engineering, economics sensitivity, SBOM |
| Phase 2D | `reports/phase-2d-findings.md`, `reports/phase-2d-product-acceptance.md`, `research/phase-2d-ai-claims-for-judges.md` | Four-persona acceptance, seven UI fixes, AI claims, competition requirements |
| Phase 2E/2F | `doc/cloudflare-compatibility-spike.md`, `doc/data-portability.md`, `reports/phase-2f-findings.md` | Durable Object storage port; Workers runtime validation |
| Phase 3 | `reports/phase-3-closeout.md`, `reports/phase-3-deployment.md` | Atomic `transactionSync`, 12 fault-injection tests, live validation 25/25, cloud export/restore 20/20, toolkit |
| Phase 4 / 4.1 | `reports/phase-4-redesign.md`, `reports/phase-4-release.md`, `reports/phase-4.1-deployment-correction.md` | “Care, not popularity.” redesign; production browser acceptance 38/38; interactive production restored |
| Phase 5A | `notebooks/phase_5a_competition_notebook.ipynb`, `reports/phase-5a-final-writeup.md`, `reports/phase-5a-judge-readme.md`, `reports/phase-5a-video-storyboard.md`, `reports/phase-5a-public-release-checklist.md` | Draft submission artifacts under owner review |

## 2. Phase 2A audit gaps → Phase 5A status

The Phase 2A independent audit scored the then-candidate **40/100** and named three submission gaps. What happened since:

| Gap | Phase 2A finding | Phase 5A status |
|---|---|---|
| **COMP-01** Notebook | Phase 1 notebook imported local modules, read precomputed JSON, no portable setup or error analysis | **Addressed (pending owner Kaggle run).** `notebooks/phase_5a_competition_notebook.ipynb` is self-contained from two hash-checked public-domain CSVs: episodes, features, baselines, logistic + LightGBM fits, cluster-bootstrap intervals, four figures, calibration/error review, and a rules walkthrough that proves funding ignores model scores. Phase 1 notebook remains marked SUPERSEDED |
| **COMP-02** Demo/interactive | Manual close only; sessions not isolated; no hosted demo | **Addressed.** Phase 2B-R independent reverification (63/63 API, 17/17 browser); Phase 3 atomic transactions (12 fault-injection tests) and live 25/25; Phase 4.1 production browser acceptance **38/38** on the public URL; isolation tested with 5 concurrent users; live simulation at https://pawdividend.elasticbanana.com/ |
| **COMP-03** Fund-flow and cost framing | Unvalidated cost/value assumptions; why matching vs direct grant unclear | **Addressed in narrative.** Final write-up states who pays, how money reaches the rescuer, what is simulated, the reversion counterfactual (`estimated`), the honest cost gap, and no causal claims. The write-up keeps the numbers labelled |

## 3. Rubric assessment (evidence, strengths, weaknesses)

### 3.1 Data Science & Modeling — 30%

**Strongest evidence**

| Evidence | Result | Tag | Where |
|---|---|---|---|
| Austin advisory comparator (the deployed model) | AUROC **0.7372**, Brier **0.2050** on unseen animals (2021–22; n=20,916 scored); forward window 0.7372 / 0.2042; baselines (prevalence, age/species score) lower; animal-clustered 95% CI [0.7303, 0.7441] | `derived` | `artifacts/public/phase2c_advisory_model_benchmark.json`; reproduced in the Phase 5A notebook |
| Phase 0B H1 adoption difficulty | Grouped Rescuer+image holdout QWK **0.4150** [0.3658, 0.4664], Class-4 AUROC **0.7746** [0.7486, 0.7979] (n=3,005 across 5,558 components); static pre-outcome A1 QWK 0.3200 / AUROC 0.7281 | `observed` | `research/hypothesis-register.md`; historical snapshot, restricted data absent |
| Phase 0B H2 Pawpularity | Frozen ConvNeXt-Tiny ridge RMSE **18.1927** [17.4860, 18.8901], Spearman 0.4341 vs constant mean 20.7307; 12 handcrafted flags **20.7557** (failed gate) | `observed` | Same; includes an honest negative result |
| Phase 0B H4 donor targeting | On untouched n=10,017 holdout, **no** learned/RFM policy beats fixed 1:1 — all Holm-Bonferroni p = 1.0; MDE 1.015 pp at ~2% response | `observed` | `reports/causal-fundraising-report.md` |
| Phase 0B H4/EXP-009 counterfactual | Per 1,000 solicitations: direct grant $1,657.24; fixed 1:1 $1,694.38; capped 50% + full reversion $1,731.47; retained by sponsor $1,155.82 | `estimated` | Same |
| Phase 0B H5 allocation | Synthetic 40% budget: hybrid Pareto high-risk coverage **97.57%** vs popularity 17.66%; Gini 0.7439 vs 0.7982; 0 overspend; 16-thread stress, 2,000 requests | `synthetic` | `research/hypothesis-register.md` |
| Phase 0B/1 H6 efficiency | ~12.5 MB ONNX+LightGBM; 5.816 ms p50 ONNX; LightGBM 0.040 ms; 9,508.8 RPS at 679 MB RSS; ~$1.01 / $2.58 / $16.25 per 1k / 10k / 100k MAU | `observed` local / `estimated` cloud | `reports/computational-efficiency-report.md` |
| Deployed model parity | Pure-Python tree walker matches LightGBM raw scores to a max absolute difference of **1.3e-15** (2,500 rows); 0.038 ms p50 per animal; no LightGBM/ONNX/Torch import at runtime | `derived` | `artifacts/public/phase2c_advisory_model_benchmark.json` |
| Reproducible notebook | Hash-checked CSVs, seed 42, cohort fingerprints, baselines, calibration/error review, separation check | `derived` / `synthetic` | `notebooks/phase_5a_competition_notebook.ipynb` |

**Strengths.** The modelling story is disciplined: baselines beside every model, an honest null result that actually changed the product (donor-targeting ML removed), an explicit separation between a validated advisory model and the deterministic funding rules, and an exported pure-Python model whose parity is measured. The new notebook directly answers the Phase 2A modelling gap with visual validation, error analysis and limits.

**Weaknesses.** (1) Phase 0B restricted data is absent from the repository, and **SCI-01** stands: preprocessing was not strictly isolated from held-out feature distributions and no clean rerun was produced — all Phase 0B numbers are historical snapshots. (2) The deployed Austin model is a **US municipal-shelter** model: transfers, return-to-owner and euthanasia sit in the negative label; it is not a Malaysian adoption probability. (3) The 2021–2022 frozen evaluation cohort was visible to earlier development fits; there is **no prospectively untouched external test**. (4) The tree model's increment over the age/species baseline is modest. (5) H4/H5 evidence is `estimated`/`synthetic` and external validity to Malaysian online donors is unproven. These limits are stated in the notebook, write-up and model card; they must stay visible, not be smoothed over.

### 3.2 Impact & Viability — 30%

**Strongest evidence**

| Evidence | Detail | Tag | Where |
|---|---|---|---|
| Humanitarian problem | Older, medical and plain-looking animals wait for a viral share; sponsors cannot see where money lands; donors cannot verify a promised match | design framing | `doc/product-definition.md`, `research/hypothesis-register.md` |
| Mechanisms | Designated-need gifts; capped 1:1 sponsor match; **explicit pre-campaign sponsor reversion consent**; verified-charity route (independent rescuers must use a partner charity); watermarked simulated receipts separating personal gift from sponsor match | implemented | `src/pawdividend/{ledger,eligibility,receipts,charity_admin}.py` |
| Live working demo | https://pawdividend.elasticbanana.com/ — `/api/health` 200 `{"status":"ok","mode":"sandbox_simulated_only","live_fundraising_enabled":false}` (checked 2026-12-18); production browser acceptance **38/38**; live functional validation **25/25** | observed | `artifacts/public/phase4_1_production_browser_evidence.json`, `phase4_live_validation.json` |
| Abuse & isolation controls | 3 sessions per client, 6 workspace creations/min, 30-min TTL, 24 workspaces; default-deny hosts; hardened headers; PII pattern rejection; RBAC; idempotency; 5 concurrent users tested; Durable Object per-workspace storage | observed | `doc/privacy-and-data-retention.md`, `artifacts/public/phase3_live_validation.json` |
| Financial integrity | `transactionSync` atomic transactions; 12 fault-injection tests prove no partial postings; reconciliation re-derives every balance; 0 overspend in concurrent stress; corrections with lineage | observed / synthetic | `reports/phase-3-closeout.md`, `doc/financial-invariants.md` |
| Reversion economics | Without reversion a capped match can leave the charity worse off than a direct grant ($1,155.82 vs $1,657.24 per 1,000 — `estimated`); with full consent-based reversion matching can exceed a direct grant ($1,731.47) | `estimated` | `reports/causal-fundraising-report.md` |
| Simulation-only safeguards | `LIVE_FUNDRAISING_ENABLED = False`; `PAWDIVIDEND_LIVE_MODE=1` aborts startup; live payment adapter refused (422); official tax-receipt toggle refused (400); DB constraints keep receipt flags at zero | observed | `README.md`, `src/pawdividend/config.py`, live validation evidence |

**Strengths.** A real, working, tested product already deployed in simulation, with the money-flow story kept simple and auditable. The evidence-driven pivot (drop donor-targeting ML after a null result; make reversion consent explicit) is a credibility differentiator for “effectiveness and feasibility”.

**Weaknesses.** (1) **No real donors, sponsors, charities or rescuers have been measured** — conversion, sponsor demand and donor elasticity remain unvalidated; no pilot has run. (2) **Operating gap is real and stated**: expected standalone cost at 1,000 monthly visitors is $137.03/month (mostly volunteer-priced verification/support labour) vs an illustrative 5% sponsor allowance of $18 → gap $119.03; charity-integrated $84.97 → gap $66.97. Restricted gifts never fund software. (3) Some judges may ask whether “ML does meaningful work” when funding decisions are rules-based; the answer is the validated advisory comparator plus the research history, and the product deliberately keeps the model away from money. (4) Sponsor reversion is optional (consent); a sponsor who withholds consent leaves unspent funds retained. (5) Winner-delivery obligations are unknown until the Rules page is saved (R16).

### 3.3 Functionality & UX — 20%

**Strongest evidence**

| Evidence | Result | Where |
|---|---|---|
| Production browser acceptance (Chromium, public URL, 3 contexts: fresh desktop 1280, returning desktop, fresh mobile 390) | **38/38** — workspace boots, hero and portraits render, all five sections navigate, simulated checkout receipt separates personal gift and includes no official-tax claim, operator reconciliation PASS with MYR and USD groups, no application console/page errors | `artifacts/public/phase4_1_production_browser_evidence.json` |
| Live functional validation | **25/25** — personas, accounting, live-payment refusal, tax-toggle refusal, reconciliation PASS, exports, second-browser isolation, 5 concurrent users | `artifacts/public/phase4_live_validation.json`, `reports/phase-4.1-deployment-correction.md` |
| Accessibility / responsive audit | 320/390/768/1280/1920: no horizontal overflow, 0 controls under 40 px, 0 console errors; 44 px targets; WPS check-build 0 errors / 0 warnings (Phase 4) | `artifacts/public/phase4_redesign_audit.json`, `reports/phase-4-release.md` |
| Independent harnesses | Phase 2B-R API 63/63, browser 17/17; test suite 134 passed at Phase 4.1 | `reports/phase-2br-independent-reverification.md`, `reports/phase-4.1-deployment-correction.md` |
| Visible AI boundary | After profile creation the panel shows documented-care rules signal and the advisory comparator with the sentence “Research comparison only: it never sets eligibility, priority or funding.”; abstains on missing species/age | `src/pawdividend/static/app.js` |
| Blocked-abuse path | Unverified organisation approval is disabled with “Blocked: verify organisation first” | `src/pawdividend/static/app.js` |

**Weaknesses.** The sandbox persona switcher is not authentication; workspaces are disposable (30-minute TTL) and capped at 24; the standalone path has one in-process workspace registry (Cloudflare Durable Objects solve concurrency); this is a demonstration-grade product, not a registered charity’s production financial system. One Playwright test was observed to fail once in the Phase 5A full-suite run and **passed 1/1 in isolation** — a harness race after profile creation, not a product defect (recorded in `reports/phase-5a-review-gate.md`). External usability testing beyond owner acceptance has not happened.

### 3.4 Operating Cost & Margin — 10%

**Strongest evidence**

| Item | Number | Tag | Where |
|---|---|---|---|
| Advisory comparator inference | 267 KB JSON, pure Python, **0.038 ms** p50 (p95 0.047 ms) per animal; no GPU, no model server; no LightGBM/ONNX/Torch at runtime | observed | `artifacts/public/phase2c_advisory_model_benchmark.json` |
| Technical hosting | ≈ **$1.26/month** at 1,000 MAU expected; $5.03 at 10,000; $28.04 at 100,000 (Phase 1 model); judge-sized demo host estimate **$3–5/month** | estimated | `reports/phase-1-findings.md`, `doc/hosting-recommendation.md` |
| Illustrative 1,000-visitor scenarios (hypothetical, includes volunteer-priced labour) | Standalone: conservative $255.33 / expected $137.03 / favourable $94.95 per month; charity-integrated: $142.61 / $84.97 / $68.46 | estimated | `research/phase-2c-fundraising-economics.md`, `phase2c_fundraising_sensitivity.json` |
| Gap after illustrative 5% sponsor allowance | Standalone expected gap **$119.03/month**; integrated **$66.97/month**; even favourable shows a gap ($57.15 / $30.66) | estimated | Same |
| Cost-recovery options (none agreed) | Sponsor allowance 5–15% (from sponsor budget, never from restricted gifts); $50/month platform sponsor; $40/month participating-charity fee (unrestricted funds); grant/hosted infrastructure | hypothetical | Same |

**Weaknesses.** All figures are estimates; no invoice, quote, processor agreement or sponsor commitment exists. Human verification/support dominates compute by ~40–180× at early scale. “Margin” is not a commercial objective — PawDividend is an open-source hackathon deliverable and Elastic Banana does not run fundraising. The gap must be stated honestly and the operator supplies hosting/volunteer time or a funder; do not re-open new economic modelling workstreams for Phase 5A.

### 3.5 Write-up & Video — 10%

**Prepared in Phase 5A:** `reports/phase-5a-final-writeup.md` (≤ 1,500 words; required documentation sections; SCI-01 caveat), `reports/phase-5a-video-storyboard.md` (≤ 3:00 with emotional hook, research beat and product demo), `reports/phase-5a-judge-readme.md` (60-second overview), `notebooks/phase_5a_competition_notebook.ipynb`, cover asset `src/pawdividend/static/social-card.png`, production screenshots in `artifacts/public/phase4_production_screenshots/`.

**Weaknesses.** The video is not recorded and the write-up links are placeholders until submission; official length/duration/format must be confirmed from the saved pages; captions/accessibility for the video should be added; the emotional story must not outrun the evidence.

## 4. Strongest differentiating evidence (ranked)

1. **Evidence-driven product pivot.** The Karlan–List analysis found no learned/RFM donor-targeting policy beat fixed 1:1 (all Holm p = 1.0 on n=10,017), so donor targeting was removed from the product; the EXP-009 counterfactual showed why unused match pools need explicit **consent-based reversion**. Very few hackathon entries show a negative result that changed the design.
2. **A clean, labelled boundary around AI.** The deployed advisory comparator is small, benchmarked against two baselines, exported to pure Python with parity 1.3e-15, abstains on missing inputs, and is labelled in the UI as “research comparison only”. Funding is decided by documented-care rules, human approval, sponsor caps and consent — and the Phase 5A notebook proves adding a model score does not change allocation.
3. **A working, independently tested, live simulation with an auditable ledger.** Production browser acceptance 38/38, live functional 25/25, atomic transactions with 12 fault-injection tests, reconciliation PASS across MYR and USD, verified-organisation gate, export/restore round-trip.
4. **Equitable allocation and financial accountability by design.** Documented-care ordering plus an organisation-rotation penalty; designated-need gifts never redirected; receipts separate personal gift and sponsor match; simulation-only locks at code, database and API level.
5. **Cost honesty and open-source adoption.** ~0.038 ms pure-Python inference; ~$1.26/month technical hosting at 1,000 MAU; an explicit labour-driven gap and cost-recovery options; MIT + CC BY 4.0; a nine-document Adoption Toolkit plus printable PDF and an operator one-page marketing guide.
6. **Audit discipline.** Independent Phase 2A audit → remediation → Phase 2B-R adversarial reverification → deployment and production browser evidence; SCI-01 narrowed rather than hidden; release verifier hashes runtime files and scans for restricted identifiers and secrets.

## 5. Positioning weaknesses and prepared mitigations

| Weakness | Severity | Why judges may press | Mitigation prepared in Phase 5A |
|---|---|---|---|
| Official requirements unverified (R1, R5, R13, R15, R16, R17) | **High** | Wrong format, missed deadline or licence conflict could invalidate the entry | Conservative plan; one-shot submission gate; owner saves the official pages and reruns `scripts/36`; release checklist blocks submission until `ARCHIVE COMPLETE` |
| No measured real fundraising outcome | **High** | “Does it actually raise money?” is the Effectiveness category | Never claim it; present mechanisms + labelled `estimated` counterfactual + the pilot as next step; write-up states no real donations measured |
| “Does ML do meaningful work?” when funding is rules-based | **High** | Modeling is 30% of the rubric; data page may expect ML in the product | The advisory comparator is visible in the UI and reproduced in the notebook; the research history (H1–H6) shows real modelling; the boundary itself is the contribution; owner should seek an organizer clarification if the official text is ambiguous |
| Austin model is not Malaysian | Medium | External validity | Labelled “Austin, TX comparison data”, never a Malaysian probability, abstains on missing inputs; document states local data/consent is the swap condition; note the comparator never decides money |
| Phase 0B restricted data absent; SCI-01 | Medium | Reproducibility of headline research | Reported as historical snapshots; limitation stated in notebook, write-up, claims register; no clean-rerun claim; public notebook reproduces the Austin comparator end to end |
| Operating gap / estimates | Medium | Cost & Margin 10% | Quantitative, labelled estimates; no invoices claimed; cost-recovery options; charity-integrated scenario; technical hosting is genuinely tiny |
| One submission per team (owner-confirmed) | Medium | No second attempt | All artifacts reviewed before submission; release checklist; nothing is submitted in Phase 5A |
| Hosted demo availability during judging | Low–Medium | Live URL required throughout judging | Deployed on Cloudflare; disposable workspaces; failure playbook in demo plan; video fallback; health endpoint |
| Video emotional balance | Medium | Screening shortlist | Timed storyboard: problem in first 20 s, working product next, evidence and limitations last; AI-generated imagery labelled fictional |
| One flaky Playwright test in full suite | Low | Engineering impression | Recorded; passes 1/1 in isolation; no production change made (feature freeze) |

## 6. Recommended positioning and claims discipline

**One-sentence positioning.** PawDividend is an open-source, simulation-only fundraising workspace that pairs documented-care rules and human approval with a capped 1:1 sponsor match, consent-based reversion grants, an audit-ready double-entry ledger, and a small, openly benchmarked advisory adoption comparator that never decides funding.

**Three claims we can defend to a judge.**

1. A deployed, working simulation where every simulated gift, sponsor match and reversion grant reconciles to the integer cent and is exportable.
2. An evidence-driven AI boundary: a validated Austin comparator that advises only, beside a reproducible notebook that shows baselines, visual error analysis and its limits; the research record includes a negative result that changed the product.
3. Honest cost transparency and open-source adoption: MIT/CC BY, toolkit for operators, tiny technical hosting, an explicitly stated labour gap and no pretence of being a commercial service.

**Claims to avoid.** “Increases adoptions/donations/funds raised”; “predicts Malaysian adoption”; “AI decides where the money goes”; “official tax receipt”; “guaranteed match”; “validated by a charity/shelter” (no pilot has run); any statement that Phase 0B was a clean rerun.

**Category positioning.** Lead with the Main Prize narrative and Low-Cost Deployment; claim community-activity or paid-digital-feature prizes only if the official Tracks & Awards criteria are confirmed and matching evidence exists.

## 7. Phase 5B addendum — skeptical judge questions and prepared answers

These are the questions an adversarial judge is most likely to ask, with answers anchored in evidence already in the repository.

| Judge question | Prepared answer | Evidence |
|---|---|---|
| What does this do that a spreadsheet and a payment link cannot? | Designated-need gifts restricted to one approved need; a capped 1:1 sponsor match checked at submission; consent-based reversion grants; a verified-organisation gate; operator approval; a double-entry ledger that re-derives every balance and reconciles across currencies; CSV/JSON export; simulation-only locks | `doc/financial-invariants.md`; `reports/phase-3-closeout.md`; live validation 25/25 |
| Is this really AI, or a rules engine with a model bolted on? | Both are explicit. Funding is deterministic documented-care rules + human approval. The deployed AI is the advisory Austin comparator (AUROC 0.7372 / Brier 0.2050 unseen, baselines shown, pure Python, parity 1.3e-15, abstains). The research record includes H1 0.7746 Class-4 AUROC, H2 RMSE 18.1927 vs 20.7307, and the donor-targeting null result. No donor-targeting ML was shipped | Notebook; `doc/advisory-model-card.md`; `research/hypothesis-register.md` |
| What did the research actually establish? | Historical PetFinder.my ranking signal (`observed`); image-embedding signal on Pawpularity (`observed`) with a failed 12-flag negative result; no reliable donor-targeting gain (`observed`, all Holm p = 1.0); reversion economics (`estimated`); allocation equity in simulation (`synthetic`); lightweight runtime (`observed` local / `estimated` cloud). No Malaysian live probability and no clean Phase 0B rerun (SCI-01) | `reports/phase-5a-rubric-review.md` §3.1; notebook Part 1 |
| Why trust AUROC 0.7372? | Fixed pre-specified protocol; hash-checked public-domain inputs; baselines beside the model; animal-clustered bootstrap intervals; reliability and per-species calibration review; 2023–2025 excluded; no tuning on the evaluation cohorts. It is modest and explicitly not a Malaysian probability | `notebooks/phase_5a_competition_notebook.ipynb`; `phase2c_advisory_model_benchmark.json` |
| Does it raise more money or get animals adopted? | We do not claim it. No real donor, sponsor or adoption outcome has been measured. The mechanism proposals are grounded in an estimated counterfactual and synthetic simulation; a pre-registered charity pilot is the next step | Write-up “Limits”; rubric review §3.2 |
| How is allocation equitable? | Needs are approved on documented care (category, urgency, evidence); sponsor pools are scoped by state/category and capped per gift; donors browse in documented-care order; consented reversion uses the same rules plus an organisation-rotation penalty. Synthetic 40%-budget run: 97.57% high-risk coverage vs 17.66% popularity-first, 0 overspend — simulated | Notebook Parts 2–3; `research/hypothesis-register.md` |
| Who is accountable for the money? | The charity operator (registration, legal solicitation, receipts, donor disclosures); PawDividend is software, not a fiscal sponsor. Independent rescuers route through a verified partner charity. Restricted gifts never pay for software; an allowance is the sponsor’s own budget. Live money is locked | Write-up “Who pays”; `doc/financial-responsibility-matrix.md` |
| What stops abuse? | Per-browser disposable workspaces behind a server-issued capability; 3 sessions/client, 6 creations/min, 30-min TTL, 24 workspaces; default-deny hosts; PII pattern rejection; idempotency; verified-org gate; one atomic transaction per operation with 12 fault-injection tests; no third-party scripts | `doc/privacy-and-data-retention.md`; `reports/phase-3-closeout.md`; live validation |
| Can a small shelter afford and run it? | MIT/CC BY; nine-part toolkit + printable PDF; self-host container or Cloudflare Workers path; demo host ≈ $3–5/month and compute ≈ $1.26/month at 1,000 MAU; honest labour-driven gap of $119 (standalone) or $67 (integrated) per month at 1,000 active users | `research/phase-2c-fundraising-economics.md`; `doc/adoption-toolkit/` |
| What if the official rules require AI in funding decisions? | That requirement is not yet verifiable; the official pages have not been saved. The product design does not let a model decide money. The owner checklist sets out the search terms, interpretation cases and escalation path — no invented requirement, no claim of compliance | `research/phase-5b-official-pages-owner-checklist.md` §4 |
| What have you not proven? | Real fundraising uplift; Malaysian adoption prediction; adoption or welfare outcomes; real operating invoices; external usability; Phase 0B clean rerun. Each is stated in the write-up, notebook and model card | `reports/phase-5a-rubric-review.md` §5 |

**Discipline for answers:** cite the artifact, name the evidence tag (`observed` / `derived` / `estimated` / `synthetic`), and end on the limit. Never claim measured fundraising, adoption or welfare improvement.

## 8. Phase 6C refresh — assessment against the final shipped implementation

**Date:** 2026-12-18 · **Authoritative rubric:** the organizer's PetFinder.my page was retrieved in Phase 6A (`research/competition-official/authoritative-rubric-2026-12-18.{html,md}`); weights and the “no data science or ML behind them → not eligible” rule and “ML solves a real part of the product rather than being bolted on” wording are now taken from that page, not from secondary trackers.

### 8.1 What changed since Phase 5A

| Phase | Contribution now visible to judges |
|---|---|
| 6A | Mechanism selection: sponsor planning vs care runway; authoritative rubric; both defect investigations; recommended care runway |
| 6A.1 | Multi-shelter dataset acquisition (Austin, Long Beach, Louisville, Sonoma, Dallas), 472,443 harmonised episodes; comparative validation; LOSO; **recommended pooled multi-shelter competing-risks model** |
| 6B | Release candidate trained only on redistributable sources (Austin public domain, Long Beach CC BY 4.0, Louisville PDDL; 180,371 episodes); compact 336 KB pure-Python artifact (parity 2.1 × 10⁻⁸, 2.38 ms/profile); comparative validation and missingness/temporal-alignment ablations |
| 6C | Uncertainty handling (abstention, sensitivity screening, manual budgeting, unreached-quantile semantics, horizon and exit clarification), currency-unit usability pass, real workerd + production verification, deployment (commit `06cb9ab6`), notebook/write-up/README refresh |

### 8.2 Rubric assessment (final implementation)

**Data Science & Modeling — 30% (strongest improvement).** The shipped ML is now the Care Runway Planner, not only an advisory comparator:

- Multi-shelter weekly discrete-time competing-risks model (12 weekly bins, 84-day horizon) trained on **180,371** harmonised episodes from three US public shelters with established redistribution rights. Sonoma and Dallas were **external evaluation domains only** and are disclosed as previously examined (not untouched holdouts).
- Internal chronological macro: adoption 84 d **Brier 0.1735 / AUROC 0.8154**, duration MAE **16.9 days**, target-80 coverage **0.821**, pinball q80 **6.97** vs the species × age Aalen–Johansen baseline at 0.232 / 0.576 / 21.7 days / 9.47 — a large, consistent gain over a sensible statistical baseline.
- External limits are owned explicitly: Sonoma 0.1225 / 0.863; **Dallas 0.3610 / 0.6263 with adoption 4.1% predicted vs 39.6% observed and +18.5 day duration bias**. Base-rate calibration does not transfer to a very different, activity-based shelter.
- Honest error analysis beyond accuracy: quantile (pinball) loss, central-80 interval coverage vs 80th-percentile target coverage reported as distinct statistics, subgroup calibration by species and shelter, missingness-as-shelter-identifier (rule accuracy 1.0), forced-missing robustness, reduced common-feature model, and a temporally aligned LOSO re-run (Phase 6A.1 LOSO corrected — not portrayed as prospective).
- Responsible productisation: low-information profiles abstain from an actionable model target and offer manual budgeting; partially complete profiles require manual selection when plausible alternatives move the typical/conservative target by more than 20% or a quantile is unreached; unreached quantiles are never presented as day-84 exits; expected days are horizon-restricted; transfer-exit and intake-vs-remaining-time semantics are stated; operator-supplied cost is visibly separated from the model estimate; stale recommendations are invalidated on input change.
- Notebook now reproduces the planner (Part 4) alongside the advisory comparator (Part 2) and asserts the funding rules ignore model scores (Part 3): 30 cells, 6 figures, 0 errors locally.
- Compact inference: 336 KB artifact, pure-Python library only, ~2.4 ms/profile, no GPU, no paid API, no new infrastructure.

**Impact & Viability — 30%.** The planner changes a concrete operator decision: it proposes a defensible starting fundraising target (e.g. `14 days × RM 25.00/day = RM 350.00`) that the operator accepts, edits or ignores; the need target is stored verbatim. It never sets eligibility, priority, ranking, matching or funding. The cap/consent/reversion economics and separation from restricted gifts are unchanged.

**Functionality & UX — 20%.** Production browser acceptance **64/64** across fresh and returning desktop and mobile sessions covers the corrected planner, portrait intake, corrected adoption label, target acceptance/editing, operator approval, sponsor-backed contribution and reconciliation PASS. Currency-unit daily cost inputs, visible arithmetic, manual budgeting and stale invalidation make the feature understandable without statistical training; methodology and limits live in the Impact & Economics section and the model card rather than the intake workflow.

**Operating Cost & Margin — 10%.** Planner inference adds ~2.4 ms per profile in pure Python; negligible hosting impact; no paid model API, no GPU, no new subscriptions. The 1,000-MAU estimate is unchanged.

**Write-up & Video — 10%.** Write-up, judge README, model cards and notebook now reflect the shipped planner. Video storyboard amendment (`reports/phase-6c-video-storyboard-amendment.md`) puts the planner at the centre of the product demonstration while retaining the established “Care, not popularity.” identity; video production remains at the readiness gate (nothing rendered).

### 8.3 Strongest differentiating evidence (ranked, final)

1. A **validated multi-shelter care-duration ML model** materially beating a statistical baseline (Brier 0.173 vs 0.232; AUROC 0.815 vs 0.576) and wired into a real operator decision (fundraising target), with documented external calibration failure (Dallas) rather than a hidden weakness.
2. **Research-driven refusal to deploy unsupported ML**: donor-targeting ML removed after a null holdout result; no “cuteness” ranking; no model input to eligibility, ranking or allocation.
3. **Responsible abstention and operator control**: low-information abstention, >20% sensitivity screening, unreached-quantile semantics, manual budgeting, operator-supplied costs, editable targets, stale invalidation.
4. **Financial accountability**: restricted double-entry ledger, capped 1:1 matching, consent-only reversion, reconciliation PASS across MYR/USD, simulation-only prohibitions verified live (422 live payment, 400 tax toggle).
5. **Compact self-contained inference** (336 KB, 2.4 ms/profile, pure Python) and a reproducible notebook.

### 8.4 Residual weaknesses a skeptical judge should still press

- US shelter data only; no Malaysian validation; Dallas shows calibration failure; missingness is a shelter fingerprint; 84-day horizon truncation; no prospective untouched external holdout.
- No measured real donation, adoption or welfare uplift; costs are operator-supplied illustrations; no local cost data.
- Video not yet produced; official Kaggle-page saved-files verification remains an owner-assisted submission gate.
