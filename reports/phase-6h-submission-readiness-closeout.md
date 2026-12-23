# Phase 6H — submission-readiness review and closeout (2026-12-23)

**Scope:** independent closeout review of the repository, live demonstration, official competition requirements, deadlines, simulation and model evidence, residual blockers, video, and submission package. **No deployment, model change, paid resource, Kaggle Writeup creation, or competition submission was performed.** Documentation-only clarifications were made locally; runtime code and the deployed revision are unchanged.

**Decision: GO for owner-authorised submission.** No submission-blocking engineering defect remains. The live demo, public repository, public dataset, public executed notebook, public video and copy-ready write-up all satisfy the official requirements. The remaining steps are owner-only: create the single Kaggle Writeup from the prepared text, attach the listed assets, verify links/visibility, and press **Submit** before **2027-02-28 23:59 UTC**.

## 1. Official requirements and deadlines (authoritative archive)

Sources: `research/competition-official/kaggle-competition-pages-2026-12-18.json` (authenticated Kaggle pages retrieved 2026-12-18T23:17:41Z), `research/competition-official/authoritative-rubric-2026-12-18.md` (PetFinder.my organizer mobile page), and `research/phase-6f-official-requirements-reconciliation.md`. `scripts/36_verify_competition_archive.py` reports **ARCHIVE COMPLETE**.

| Item | Requirement / deadline |
|---|---|
| Start | 2026-12-15 |
| Entry / team merger | 2027-02-21 per the organizer mobile page (relevant only if merging teams; Kaggle Timeline snapshot lists start/final deadline) |
| **Final Submission Deadline** | **2027-02-28, 23:59 UTC** — all Writeups, attached notebooks and live demo links must be submitted and stay online through judging |
| Winners announced (anticipated) | 2027-04-30 (judging period may change) |
| Submission format | One Kaggle **Writeup** per team, **≤ 1,500 words**; editable/resubmittable until deadline; **unsubmitted drafts are not judged** |
| Required Media Gallery | Cover image, product screenshots, **YouTube walkthrough video ≤ 3 minutes** |
| Required notebook | **Public Kaggle Notebook**, attached under Project Files, runs end to end, contains the analysis/model behind the system (“websites or apps with no data science or machine learning behind them are not eligible”) |
| Required project link | **Public live working digital fundraising system** kept online through judging, plus **public GitHub repository** when code lives outside the notebook |
| Write-up must cover | Who pays and how money reaches PetFinder.my / shelters / rescuers; which payment or sponsor hooks are simulated; how the model was validated in the notebook; estimated monthly hosting + inference cost per 1,000 active users versus expected funds raised |
| Demo access / credentials | No API keys, passwords or credentials in Writeup or attached notebook (attached private notebooks/datasets automatically become public after the deadline). Current demo is public and needs no judge-only credentials |
| Data / conduct | Purely digital fundraising; no scraping or automated querying of live PetFinder.my; competition data non-commercial; external/synthetic data allowed; sandbox/simulated payments allowed |
| Winner licence | OSI-approved code licence (MIT compatible) + CC BY 4.0 documentation — `LICENSE` is MIT, `LICENSE-DOCS` is CC BY 4.0 |
| Rubric | Data Science & Modeling 30% · Impact & Viability 30% · Functionality & UX 20% · Operating Cost & Margin 10% · Writeup & Demo Video 10%; **reviewers screen entries on the demo videos first to shortlist the Top 100** |

**Compliance status:** all required assets exist and are public except the Kaggle Writeup itself, which the owner must create and submit (nothing has been submitted). The write-up covers all four required prompts and the cost estimate; the notebook is public and executed end to end; the live demo is online and simulation-only; the video is public and within the 3-minute limit.

## 2. Fresh verification performed on 2026-12-23

### Live demonstration — https://pawdividend.elasticbanana.com/

| Check | Result |
|---|---|
| `GET /` | HTTP **200**, interactive build (0 `pawdividend-static-preview` markers), no-store caching, CSP, HSTS, `X-Frame-Options: DENY`, COOP/CORP, `nosniff`, `Referrer-Policy` |
| `GET /api/health` | `{"status":"ok","mode":"sandbox_simulated_only","live_fundraising_enabled":false}` |
| `GET /version.json` | commit `06cb9ab6c484a8d4030ed6ca9aebc3491c77f227`, `mode: sandbox_simulated_only` |
| Live API acceptance (`scripts/61_phase6c_workers_acceptance.py --expected-commit 06cb9ab6…`) | **43/43** passed — planner parity, complete/partial/missing/horizon-limited profiles, abstention, manual budgeting, target acceptance/edit, portrait path, adoption label, currency/workspace isolation, live-payment refusal 422, tax-toggle refusal 400, reconciliation PASS |
| Live runtime validation (`scripts/40_workers_runtime_validation.py --skip-local-export`) | **25/25** passed — personas, accounting, receipts, failed/live payment behaviour, reconciliation, exports, isolation, 5 concurrent users |
| Production browser acceptance (`scripts/62_phase6c_production_browser.py`) | **64/64** passed — fresh and returning desktop (1280) and mobile (390): interactive hero/cards/images, all 5 tabs, planner complete target formula, sensitivity abstention, manual budgeting, stale invalidation, portrait intake, corrected adoption label, target acceptance/edit, operator approval, sponsor-backed receipt, reconciliation PASS, no horizontal overflow, no application console/page errors |
| Frontend state | interactive production build; static preview marker absent; service worker v3; no broken assets |

The deployed code is **feature-frozen** at `06cb9ab6`; `scripts/44_verify_deployed_revision.py` confirmed **6/6** — 13 later commits at run time touched documentation/evidence only and no runtime-allowlist file changed. Local documentation edits in this closeout are also outside the runtime allowlist and do not change the deployed revision.

### Repository and release gates

| Gate | Result |
|---|---|
| `.venv/bin/python -m pytest -q` | **162 passed** (127 s; includes Playwright E2E, release verifier, web-standards, fault injection) |
| `scripts/31_verify_release_candidate.py` | passed — 54 runtime files, 117 files leak-scanned, 206 needles, **errors []** |
| `scripts/32_git_history_audit.py` | passed — 57 commits, **findings []** (552 stageable files before this report; 553 including it) |
| `scripts/36_verify_competition_archive.py` | **ARCHIVE COMPLETE** (9 official pages, 5 required saves, SHA-256 recorded) |
| `scripts/44_verify_deployed_revision.py` | **6/6**, deployed revision ancestor of HEAD, docs-only changes since deploy |
| `scripts/69_phase6f_sanitization_audit.py --reharmonize` | **6/6** — no forbidden columns, required columns present, row counts unchanged, Karlan–List no direct identifiers, no row-level keys, re-harmonisation identical |
| `scripts/66_validate_phase6d_notebook.py` | **8/8** — local clean-kernel execution checks, metrics reproduced |
| `scripts/38_export_restore_roundtrip.py` | passed — 10 tables, 2 currencies, **0 mismatches**; reconciliation exact before and after; 3 reversion grants |
| Git state / remote | clean tracked tree before this closeout; `HEAD bef8509efeee1054e7ad514814265f04109b4535` matched `origin/main`; no tracked `data/`, `build/`, `dist/`, `.venv/`, DB/secret files |
| Public endpoints | GitHub API **200** (`private: false`, `visibility: public`); Kaggle release dataset API **200**; Kaggle release notebook page **200**; live site **200** |
| YouTube | `https://youtu.be/YerEHjC2dlo` HTTP **200**; oEmbed returns expected title/author; page metadata `isUnlisted: false`, `playableInEmbed: true`, `lengthSeconds: 175` |
| Video file (`~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4`) | H.264 1920×1080, 30 fps, 175.133 s (2:55.10), AAC audio, embedded `mov_text` captions; 85,289,866 bytes (81.3 MiB); 46-cue SRT and 1280×720 thumbnail present |
| Write-up word counts | `reports/phase-5a-final-writeup.md`: **1,445** whitespace words; copy-ready body between markers in `reports/phase-6g-writeup-copy-ready.md`: **1,407** words (≤ 1,500) |

**Live storage / simulation safety:** no real payment processor, credentials, or live fundraising path exists; `LIVE_FUNDRAISING_ENABLED = False`; live payment outcomes are refused 422; official tax-receipt toggle refused 400; receipts carry simulated watermark and flags remain zero. All animal profiles are fictional; images are labelled AI-generated; demo workspaces are isolated and disposable.

## 3. Previously identified blockers — reconciled

| Blocker | Current status | Evidence | Matters for submission? |
|---|---|---|---|
| **Transaction synchronization** (multi-statement financial atomicity on Durable Objects) | **Resolved (Phase 3).** Every synchronous FastAPI endpoint runs inside one `ctx.storage.transactionSync` callback via Worker inline-thread shim + `DurableObjectSqlAdapter.run_atomic`, scoped per DO with `ContextVar`; seeding atomic; standalone SQLite keeps `BEGIN IMMEDIATE`. | `deploy/cloudflare/worker.py`, `src/pawdividend/storage.py`, `tests/test_phase3_closeout.py` (12 fault-injection tests, all passing in 162-test suite), `reports/phase-3-closeout.md`, live reconciliation PASS in 43/43 and 25/25 runs | **No blocker** — closed. No action needed. |
| **Deployment secrets / gated CI** | **Closed as a submission concern; future convenience item.** No secrets/API keys in repo (release verifier + git audit clean; only `.env.example` docs). GitHub Actions deployment variable/secrets are absent (checked `gh variable list` / `gh secret list` = empty), so the gated `deploy_cloudflare` job stays dormant/fails closed. The live demo is already deployed manually and frozen; judges need no credentials. | `.github/workflows/ci.yml`, `doc/cloudflare-release-runbook.md`, `scripts/31_verify_release_candidate.py`, live health/version | **No blocker** for submission. Do **not** add secrets or redeploy now; configure CI later only if the owner wants automated future deploys. |
| **Export / restore reliability** | **Resolved for documented procedure.** Portable SQL roundtrip reproduced today: 10 tables, 2 currencies, 0 mismatches, reconciliation exact. Production Cloudflare object export→standalone restore verified Phase 3 20/20 with content-based freshness checks; cold-storage export lag measured ~63–65 s. Docs now state verified status instead of “unverified”; stale runbook/hosting/spike wording corrected. | `scripts/38_export_restore_roundtrip.py`, `artifacts/public/phase3_cloud_export_restore.json` (20/20), `doc/data-portability.md`, `reports/phase-3-closeout.md` | **No blocker** for submission (workspaces disposable, judges need no export). Re-running cloud export needs `CLOUDFLARE_API_TOKEN` and is unnecessary for judging; future backup/migration hardening only. |
| **Official requirements archive** | Resolved — `ARCHIVE COMPLETE`, 9 official Kaggle pages saved; organizer rubric archived. | `research/competition-official/` | **Closed.** |
| **Dataset privacy / redistribution** | Resolved — snapshot v1.1.0 sanitised (pet names, addresses, coordinates, ZIPs withheld); 16 files, 47.7 MB; re-harmonisation identical; licences documented; captures 6/6. | `reports/phase-6f-dataset-privacy-audit.md`, `artifacts/public/phase6f_dataset_pii_audit.json` | **Met** for submission. |
| **Public release / notebook execution** | Resolved — GitHub public; public release dataset v1.1.0; public notebook version 1 COMPLETE on Kaggle CPU with internet off, 69.2 s, 8 figures, 0 errors, 16/16 checksums, metric discrepancy 0.0, retrained artifact identical to deployed model. | `reports/phase-6g-public-release.md`, `artifacts/public/phase6g_release_kaggle_execution.json` | **Met** for submission. |
| **Video upload and visibility** | Uploaded and verified public/embeddable on 2026-12-23; 2:55.10 ≤ 3:00. Owner should keep YouTube Studio altered-content disclosure = Yes and visibility Public. | `reports/phase-6e-video-production.md`, `reports/phase-6f-youtube-upload-package.md`, YouTube metadata | **Met**; owner verify Studio disclosure/subtitle settings remain saved. |
| **Kaggle Writeup creation and submission** | **Not yet done by design.** Copy-ready title/body and attachment list prepared; no API credential or submission action touched. | `reports/phase-6g-writeup-copy-ready.md`, `reports/phase-6g-final-submission-package.md` | **Remaining owner-only step** — required before deadline. |

### What is NOT a submission blocker (future product development only)

- CI/CD deployment secrets and automated redeploy pipeline (manual deploy works; current runtime frozen).
- Native Cloudflare export automation / scheduled backups / whole-namespace migration / encrypted KMS retention (export path works; workspaces are disposable).
- Physical-device manual acceptance checklist / UX-03 owner waiver (automated desktop+mobile browser evidence 64/64 passes; manual device check is optional audit hygiene).
- Live payment processing, processor/bank connectivity, asynchronous capture/settlement/chargebacks, disbursement rails, tax-receipt issuance, charity verification operations, regulatory filings (all intentionally locked; not required for simulation-only competition and prohibited without owner live-operation authorization).
- Malaysian/SEA data acquisition, local recalibration/validation, prospective pilot, measured donation/adoption/welfare uplift (honestly disclosed as unmeasured; future research).
- Additional features, model changes, commercial capabilities, or infrastructure (do not add during submission freeze).

## 4. Submission narrative, technical methodology, evaluation results and responsible-AI disclosures

These are already present in the write-up/model cards and summarized here for closeout. **Do not edit application code, model or deployed revision before submission.**

### 4.1 Submission narrative (who pays, money flow, simulated hooks, care not popularity)

- **Core principle:** documented care, not popularity. Needs are ordered by care category, urgency and supporting evidence, not photo appeal.
- **Who pays / flow:** donors give to one named, operator-approved need; a sponsor commits a capped match pool (default 1:1, integer minor units) using the sponsor’s own committed budget; at close, matched amounts pay approved needs; unspent pool funds return to the sponsor unless explicit recorded sponsor consent allows reversion grants to other approved needs; independent rescuers route through verified partner charities; optional sponsor administration allowance is separate from restricted gifts. PawDividend is software, not a fiscal sponsor.
- **Simulated hooks:** no payment processor is called; all gifts, matches, receipts and ledger postings are simulated. Receipts are watermarked “SIMULATED PROTOTYPE ACKNOWLEDGMENT — NOT A REGISTERED DONATION AND INVALID FOR TAX FILING” and separate personal gift from sponsor match. Live mode and live payment adapters are refused; official/tax-deductible receipt flags are constrained to zero. Demo profiles and animal images are fictional/AI-generated and labelled.

### 4.2 Technical methodology

- **Shipped ML: Care Runway Planner.** Weekly discrete-time multiclass competing-risks gradient-boosted tree ensemble (LightGBM protocol: 100 estimators × 5 classes, 15 leaves, lr 0.06, min child samples 200, seed 42), exported to compact JSON trees (336 KB) and scored by pure-Python tree walker (~2.4 ms/profile; no LightGBM/ONNX/Torch/paid API at serving).
- **Data:** 180,371 harmonised dog/cat shelter episodes (576,667 weekly rows) from Austin (public domain), Long Beach (CC BY 4.0, attributed) and Louisville (PDDL); equal total shelter weight; 84-day/12-week horizon; 15 intake features (species, age terms/missingness, breed/neuter terms, intake type, intake condition; no names/locations/photos/post-intake fields). Sonoma and Dallas were not training data; they are previously examined external evaluation domains, not untouched holdouts. No PetFinder.my competition records, images or restricted weights in the serving model or public dataset.
- **Product integration:** rescuer enters a few intake inputs and supplies their own daily care cost; planner reports adoption/competing-exit probabilities, expected days restricted to 84-day horizon, median and p80/p90 day buffers, and suggested target based on operator daily cost; operator may accept, edit or ignore; target formula is shown (e.g. 14 days × RM 25.00/day = RM 350.00); inputs are never silently imputed; changing inputs invalidates stale recommendation; model never decides eligibility, priority, ranking, matching or funding.
- **Uncertainty handling:** low-information profiles (3+ optional inputs unknown) abstain from model target and offer manual budgeting (operator-selected care days × daily cost); partial profiles are sensitivity-screened by enumerating plausible alternatives; if typical/conservative target span >20% or quantile unreached within horizon, manual selection required; unreached quantile returns `days: null`, never day-84 exit; transfers not assumed to end all care obligations; estimate is from intake, not remaining care time.
- **Secondary research-only comparator:** Austin Animal Center 30-day non-adoption model (AUROC 0.7372 / Brier 0.2050 on unseen 2021–2022 animals; pure Python ~0.04 ms; abstains on missing species/age; explicitly labelled research comparison only; never sets eligibility, priority or funding).
- **Financial engine:** rules-based documented-care allocation plus human operator approval; restricted gifts, capped sponsor pools, consent-based reversion grants, integer-cent double-entry ledger, per-currency isolation (MYR/USD), reconciliation, CSV/JSON exports; atomic `transactionSync` transactions with fault-injection tests.
- **Negative results that shaped product:** donor-targeting ML on Karlan & List (2007) randomized direct-mail data did not beat uniform 1:1 matching (Holm-adjusted p = 1.0); photo-quality flags did not predict Pawpularity; therefore a popularity/cuteness ranker was not shipped.

### 4.3 Evaluation results (honest, with limits)

| Evaluation | Result |
|---|---|
| Internal chronological validation (Austin 2021–22, Long Beach 2024–25, Louisville 2025–26H1) | Adoption by 84 d **Brier 0.1735 / AUROC 0.8154** vs species×age Aalen–Johansen baseline 0.2316 / 0.5757; duration MAE **16.89 days** vs 21.75; central-80% interval coverage 0.912; p80 target coverage 0.821; p80 pinball 6.97 vs 9.47 |
| External evaluation | Sonoma **Brier 0.1225 / AUROC 0.863**; **Dallas calibration failure: Brier 0.3610 / AUROC 0.6263; adoption 4.1% predicted vs 39.6% observed; duration bias +18.5 days** — documented, not hidden |
| Compact export parity | Pure-Python vs LightGBM max abs probability difference **2.67e-08**; retrained notebook artifact vs deployed model **0.0** |
| Kaggle notebook execution | Public release notebook version 1 COMPLETE, CPU only, internet off: **69.2 s**, 677 MB peak RSS, 8 figures, 0 errors, 16/16 checksums, metrics identical to recorded Phase 6B (discrepancy 0.0), planner decisions 5/5, documented-care order invariant True |
| Product verification | Live API acceptance **43/43**, live runtime validation **25/25**, production browser acceptance **64/64**, local export/restore **0 mismatches**, repository tests **162 passed** |
| Synthetic allocation simulations | 40%-budget scenario covered 97.57% of high-adoption-risk needs under documented-care allocation + reversion vs 17.66% for popularity-first ordering (synthetic; zero overspend; not measured real outcomes) |
| Costs | Pure-Python inference ~0.04 ms advisory / ~2.4 ms planner per profile; hosting estimate ~$1.26/month at 1,000 monthly active users on current scale/estimate; standalone expected cost ~$137/month vs integrated ~$85/month incl. verification/support, against illustrative 5% sponsor allowance ~$18/month — clearly labelled estimates, no paid API |
| Claims we do NOT make | No Malaysian validation or calibration; no guaranteed fundraising coverage; no measured increase in donations, adoptions or welfare; no claim that transfer ends all care; no claim model estimates remaining care time |

### 4.4 Responsible-AI disclosures

- **Human control / decision boundary:** models never determine eligibility, approval, ranking, matching or funding; documented welfare rules and human operator approval decide needs; planner target is suggestion only (`target_is_suggestion_only: true`, `operator_override_allowed: true`, `funding_coupling: none`) and operator-supplied cost is not a model estimate.
- **Abstention and uncertainty:** low-information profiles abstain to manual budgeting; material missing-input sensitivity or unreached quantiles require manual selection; unknown inputs are not silently imputed; horizon-truncated expected days and limitations are stated in UI and docs; model card (`doc/care-runway-model-card.md`) and advisory model card (`doc/advisory-model-card.md`) record out-of-scope uses.
- **Data ethics and privacy:** training uses only redistribution-established public shelter data (Austin public domain, Long Beach CC BY 4.0 with attribution, Louisville PDDL; Karlan–List CC0 for research only); public dataset v1.1.0 withholds pet names, street addresses, exact coordinates and ZIP codes; no PetFinder.my scraping or competition data redistributed; synthetic fictional profiles and labelled AI-generated animal portraits; no real donor/rescuer personal data.
- **Transparency / provenance:** MIT code, CC BY 4.0 docs, third-party notices, model card, dataset provenance and checksums; videos/images/narration AI disclosures; receipts explicitly simulated and not tax-deductible; no deceptive claims of real fundraising or adoption impact.
- **Security / financial safeguards:** no live money, live payment refused, tax toggle refused, workspace isolation, atomic ledger transactions, reconciliation across MYR/USD, rate/session caps, privacy disclosures (workspace-scoped rather than per-person in the demo, documented).

## 5. Video requirements and production plan

**Official requirement:** a YouTube walkthrough video of **3 minutes or less** in the Kaggle Writeup **Media Gallery** (with cover image and product screenshots). The video is the **first screening instrument** for the Top 100, so problem, working product and why it matters must be visible early; video editing polish earns no extra credit beyond clarity/accuracy. Writeup & Demo Video is 10% of the rubric.

**Current asset — no new production required:**
- Approved film: `~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` — **2:55.10** (175.133 s), 1920×1080, 30 fps, H.264 High/yuv420p/bt709 + AAC stereo 48 kHz, burned-in captions plus embedded caption track, faststart, 81.3 MiB. Runtime is within the 3:00 limit; earlier plan target 2:50 was exceeded due to added planner/reproducibility proof, but compliant.
- Uploaded: **https://youtu.be/YerEHjC2dlo**; public and embeddable verified 2026-12-23 (`isUnlisted: false`, `playableInEmbed: true`, length 175 s, title matches).
- Thumbnail: `reports/phase-6f-youtube/thumbnail-1280x720.jpg` (also at `~/pawdividend-video/out/youtube-thumbnail-1280x720.jpg`).
- Captions/SRT: `reports/phase-6e-video/captions.srt` (46 cues; copy in video workspace).
- Storyboard/evidence: `reports/phase-6e-video/` (`final-storyboard.md`, `final-narration-script.md`, `film-evidence-lock.json`, `film-qa-report.json`), QA 29/29, evidence lock 11/11, live capture 32/32 against revision `06cb9ab6`, expenditure US$0.7271 of US$5.00 cap, original procedural soundtrack, synthetic voice disclosed.

**Production plan (already executed; freeze unless owner requests a new edit):**
1. Keep the uploaded public video, thumbnail, captions and AI disclosure as-is; attach the URL to the Kaggle Media Gallery and cover image/screenshots. In YouTube Studio verify visibility **Public**, audience **not made for kids**, altered/synthetic content disclosure **Yes** (AI-generated animal images + synthetic narrator voice + simulated money), captions English, thumbnail set.
2. If owner requests a re-cut/re-capture, reuse the reusable browser-video-capture workflow documented in `reports/phase-5b-video/10-workspace-tooling-and-budget.md` and `reports/phase-5b-video/05-browser-capture-checklist.md` (and the generic browser-video-capture skill/toolchain): local workspace `~/pawdividend-video`; fresh private Chromium/Playwright contexts at 1920×1080, capture live production URL at frozen revision `06cb9ab6` with `scripts/capture_film_clips.py`-style browser capture (no mockups; scripted role journey C-01…C-05 plus planner complete/abstention/manual budget/operator approval); verify `/api/health` + `/version.json` evidence lock; capture 30 fps clips and QA hold frames; render/mux with Remotion/FFmpeg (original procedural music, synthetic narration verified, captions SRT); run film QA (H.264/AAC, 1920×1080/30 fps, duration ≤180 s, −14 LUFS ≤−1.5 dBTP, captions, disclosure labels, no secrets/local paths); record hashes and update YouTube package if re-uploaded.
3. If trimming to 2:50 is desired, use the existing storyboard/film evidence to cut without changing claims; do not alter verified numbers or add unmeasured impact claims. Re-uploading would require a new public URL and replacement in the write-up/README/Media Gallery before submission.

## 6. Exact submission procedure (owner action only — nothing submitted yet)

### Step 0 — optional local documentation review / preflight

The closeout edits in this repository are documentation-only (no `src/`, `deploy/`, model or data changes) and are currently **uncommitted**. Owner may review and commit/push them to `main` after confirming `scripts/44_verify_deployed_revision.py` remains 6/6; pushing is optional for submission because the required public assets are already live. Do **not** redeploy.

Before pressing Submit, run from `~/aifurgood`:

```bash
git status --short
.venv/bin/python -m pytest -q                                   # expect 162 passed
.venv/bin/python scripts/31_verify_release_candidate.py         # errors []
.venv/bin/python scripts/32_git_history_audit.py                # findings []
.venv/bin/python scripts/36_verify_competition_archive.py       # ARCHIVE COMPLETE
.venv/bin/python scripts/44_verify_deployed_revision.py         # 6/6
.venv/bin/python scripts/69_phase6f_sanitization_audit.py --reharmonize  # 6/6
curl -sS https://pawdividend.elasticbanana.com/api/health       # live_fundraising_enabled:false, sandbox_simulated_only
curl -sS https://pawdividend.elasticbanana.com/version.json     # commit 06cb9ab6..., sandbox_simulated_only
```

### Step 1 — verify public assets in an incognito window

Open and confirm without login: live demo `https://pawdividend.elasticbanana.com/`; GitHub `https://github.com/hmarquardt/pawdividend`; Kaggle notebook `https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release` (version 1 COMPLETE public); Kaggle dataset `https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release` (v1.1.0 public); YouTube `https://youtu.be/YerEHjC2dlo` (public, ≤3 min). Confirm no secret/API key appears anywhere in the write-up or notebook.

### Step 2 — create the single Kaggle Writeup

1. Open `https://www.kaggle.com/competitions/petfinder-ai-fur-good` → **Writeups → New Writeup**.
2. **Title:** `PawDividend — care, not popularity: sponsor-matched pet-care fundraising that shows its arithmetic` (or the title in `reports/phase-6g-writeup-copy-ready.md`).
3. **Body:** paste only the text between `--- BEGIN WRITE-UP BODY ---` and `--- END WRITE-UP BODY ---` in `reports/phase-6g-writeup-copy-ready.md` (1,407 words; verify editor word count ≤ 1,500; do not paste instructions/markers). The body covers who pays / money flow / simulated hooks / notebook validation / hosting+inference cost per 1,000 users vs funds raised.
4. **Project Files:** attach public notebook `hmarquardt/pawdividend-competition-notebook-release` (version 1 COMPLETE). Do not attach the private research notebook or competition source data.
5. **Project Link:** add live demo `https://pawdividend.elasticbanana.com/` and GitHub `https://github.com/hmarquardt/pawdividend`.
6. **Media Gallery:** add YouTube video `https://youtu.be/YerEHjC2dlo`; cover image `reports/phase-6f-youtube/thumbnail-1280x720.jpg`; product screenshots from `artifacts/public/phase6c_production_screenshots/` — recommended: `1280-planner-complete.png`, `1280-planner-abstain.png`, `1280-manual-budget.png`, `1280-portrait-intake.png`, `1280-target-accepted-edited.png`, `1280-operator-approved.png`, `1280-sponsor-backed-receipt.png`, `1280-operator-reconcile.png`.
7. Confirm no credentials/API keys in the Writeup/attachments; verify all links and attachments resolve; **Save** the draft (drafts are not judged).

### Step 3 — owner final review and Submit

1. Owner reviews the rendered Writeup, word count, links, Media Gallery, YouTube Studio disclosure settings and attached notebook version.
2. Press **Submit** on the Kaggle Writeup **before 2027-02-28 23:59 UTC** (single submission per team; unsubmitted drafts are not judged; Writeup can be edited/resubmitted until deadline).
3. Confirm the entry shows as submitted on the competition Writeups page.
4. Keep the live demo, GitHub repo, public dataset, public notebook and YouTube video online through judging (anticipated winners 2027-04-30). Do **not** make them private, change runtime code, or redeploy the frozen revision `06cb9ab6` during judging unless the owner explicitly authorises a recovery action.
5. If any link breaks before the deadline, fix the Writeup and resubmit; if the demo host fails, owner may restore the same frozen deployment version via Cloudflare version history per `doc/cloudflare-release-runbook.md` without changing code/data/claims. No Kaggle submission was made by this closeout.

## 7. Verified deliverables and evidence index

| Deliverable | Path / URL |
|---|---|
| Live simulation demo | https://pawdividend.elasticbanana.com/ (revision `06cb9ab6`, simulation-only) |
| Public GitHub repository | https://github.com/hmarquardt/pawdividend |
| Public Kaggle release dataset (v1.1.0) | https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release |
| Public Kaggle competition notebook (v1, COMPLETE) | https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release |
| Public YouTube film (2:55.10) | https://youtu.be/YerEHjC2dlo |
| Final competition notebook (source) | `notebooks/pawdividend_competition_notebook.ipynb` |
| Copy-ready Kaggle write-up | `reports/phase-6g-writeup-copy-ready.md` |
| Final write-up narrative | `reports/phase-5a-final-writeup.md` |
| Judge-facing README (root) | `README.md` / `reports/phase-5a-judge-readme.md` |
| Technical methodology/model card | `doc/care-runway-model-card.md`, `doc/advisory-model-card.md`, `reports/phase-6b-release-candidate-report.md`, `reports/phase-6d-findings.md` |
| Official requirements archive/reconciliation | `research/competition-official/`, `research/phase-6f-official-requirements-reconciliation.md` |
| Dataset privacy audit | `reports/phase-6f-dataset-privacy-audit.md`, `artifacts/public/phase6f_dataset_pii_audit.json` |
| Video package / thumbnail / captions | `reports/phase-6f-youtube-upload-package.md`, `reports/phase-6f-youtube/thumbnail-1280x720.jpg`, `reports/phase-6e-video/` |
| Release & submission checklist | `reports/phase-6f-release-and-submission-checklist.md`, `reports/phase-6g-final-submission-package.md` |
| Verified deployment/cleanup runbook (updated) | `doc/cloudflare-release-runbook.md`, `doc/data-portability.md`, `doc/hosting-recommendation.md`, `doc/cloudflare-compatibility-spike.md` |
| Phase evidence artifacts | `artifacts/public/phase6c_live_acceptance.json`, `phase6c_live_validation.json`, `phase6c_production_browser_evidence.json`, `phase6g_release_kaggle_execution.json`, `phase3_cloud_export_restore.json`, `phase6f_dataset_pii_audit.json` |
| Current closeout report | this file (`reports/phase-6h-submission-readiness-closeout.md`) |

**Bottom line:** **GO** — submit after owner review, with no new engineering work, no redeployment, and no paid/commercial additions. Only the owner can create the Kaggle Writeup and press Submit; keep the frozen simulation live and the public links open through judging.
