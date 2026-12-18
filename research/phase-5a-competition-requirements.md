# Phase 5A — consolidated competition requirements (verified, owner-confirmed, secondary, assumed)

**Date:** 2026-12-18 · **Status:** Phase 5A competition-strategy input. **Nothing here is submitted, published or relied on as a binding rule unless it is marked verified-primary.**

This page consolidates `research/phase-2d-competition-requirements.md`, `research/phase-2c-competition-verification.md`, `research/competition-compliance-checklist.md` and the retrieval log in `research/competition-official/README.md`. It removes no history: the earlier pages remain the detailed record.

## 1. Authority hierarchy (strict)

| Rank | Source | Status | Use in this project |
|---|---|---|---|
| 1 | **Official Kaggle competition pages**: Overview, Submission Requirements, Data, Rules, Evaluation (plus Judges / Tracks & Awards if present), and any organizer clarification or addendum | **Authoritative — NOT YET SAVED** | Controls every requirement; nothing may be called verified until saved |
| 2 | **Owner-confirmed statements** recorded 2026-12-17 (Phase 2C): simulated/sandbox payments permitted (O1); one submission per team (O2) | Owner-confirmed, original page text not saved | Binding on the working plan; still cite the official page once saved |
| 3 | **Organizer announcement transcription** (PetFinder.my page, indexed extract; dates, deliverables, judging categories, winner-availability wording) | Secondary; `petfinder.my/AIFurGood` returns HTTP 403 to unauthenticated tooling | Working plan corroboration only |
| 4 | **Third-party trackers** (`secondary-2026-12-17-aicontest.md`, `secondary-2026-12-17-tavondo.md`) | **NOT authoritative** — corroboration only; the two disagree with each other and with O2 on submission limits | Never treated as a requirement in Phase 5A artifacts; recorded for awareness only |
| 5 | **Assumed working plan** | Assumed | Conservative plan below; must not be quoted to judges as fact |

**Phase 5A rule:** no draft submission artifact relies on a tracker for a binding requirement. Where only secondary sources agree, the draft follows the **most conservative** reading (e.g. one single submission; ≤ 1,500-word write-up; ≤ 3-minute video; public notebook; live URL kept up; public repository; MIT + CC BY 4.0).

## 2. Retrieval attempts and remaining owner-assisted access

### 2.1 What was tried (no signed-in session available)

| Date | URL | Result |
|---|---|---|
| 2026-12-17 | Kaggle `/overview`, `/data`, `/rules`, `/evaluation`, `/overview/submission-requirements`, one `/discussion/<id>` | 5,963–6,013-byte JavaScript shell only — no competition text |
| 2026-12-17 | `https://www.petfinder.my/AIFurGood` | HTTP 403 Forbidden |
| 2026-12-18 (Phase 5A, re-checked) | Kaggle `/overview` (5,963 B), `/rules` (6,013 B), `/evaluation` (5,963 B), `/data` (5,963 B), `/overview/submission-requirements` (5,963 B) | Identical JavaScript shells — still no competition text |
| 2026-12-18 | `https://www.petfinder.my/AIFurGood` | HTTP 403 Forbidden |

`scripts/36_verify_competition_archive.py` therefore still reports **`complete: false` / `ARCHIVE INCOMPLETE`** (`research/competition-official/archive_manifest.json`). The archive folder is intentionally left incomplete rather than back-filled from a paraphrase.

### 2.2 Pages that still require owner-assisted signed-in access

Signed in to Kaggle as the submitting account, save the page (Save Page As → Webpage, Complete, or print to PDF) with the exact filename into `research/competition-official/`, then run `python scripts/36_verify_competition_archive.py` until it prints `ARCHIVE COMPLETE`.

| # | Page to save | Filename | What it must settle |
|---|---|---|---|
| 1 | **Overview** (description, timeline, prizes) | `official-overview.html` | Dates and timezone, framing of the task, prizes/categories, submission summary |
| 2 | **Overview → Submission Requirements** tab | `official-submission-requirements.html` | Exact required artifacts (write-up, notebook, video, live demo, repository), length/duration limits, documentation questions, submission limits |
| 3 | **Data** | `official-data.html` | Dataset terms; whether sandbox/simulated payments are permitted (owner-confirmed O1); permitted data sources and external-data standard |
| 4 | **Rules** | `official-rules.html` | Eligibility, team size, **one submission per team vs any daily limit (R1 conflict)**, winner obligations/licence (R16), IP and open-source licence requirements, private notebook/dataset disclosure |
| 5 | **Evaluation** | `official-evaluation.html` | Exact rubric wording, weights, rating definitions, screening/shortlist process |
| 6 | **Judges** (if the tab exists) | `official-judges.html` (proposed) | Who scores and how; judge-only access/rate-limit allowance |
| 7 | **Tracks & Awards** (if the tab exists) | `official-tracks-awards.html` (proposed) | Special-award criteria and obligations (low-cost deployment, community activity, paid digital feature) |
| 8 | **Clarifications / pinned discussion** (if any) | `official-clarifications.md` (proposed) | Organizer addenda, deadline notices, rulings on simulation-only demos and on welfare rules + research notebook |
| 9 | **PetFinder.my announcement** (optional; 403 to tooling) | `owner-announcement.pdf` (proposed) | Corroborates the announcement transcription already in `research/competition-compliance-checklist.md` |

Only pages 1–5 are checked by `scripts/36_verify_competition_archive.py` today; if pages 6–8 exist, save them too and record the extra files in the phase-5A owner checklist. `research/competition-official/README.md` names the same five required pages.

**Phase 5B update (2026-12-18):** official access was still blocked on re-check (same 5,963–6,013-byte JavaScript shells; Kaggle API HTTP 401; PetFinder.my HTTP 403). A direct-URL owner checklist with corrected paths (`/overview/evaluation`, `/overview/judges`, `/overview/tracks-and-awards`), exact filenames, a per-page capture guide, the AI-eligibility interpretation cases and a recording template is in `research/phase-5b-official-pages-owner-checklist.md`.

## 3. Requirement matrix (status at 2026-12-18)

| # | Requirement (working understanding) | Status | Source / conflict | Phase 5A action |
|---|---|---|---|---|
| R1 | One Kaggle Writeup per team; submission is single and final | **Owner-confirmed** (O2); conflicts with Tavondo "up to 5 a day" (non-authoritative) | Official Rules page needed | Plan for a single, final submission; owner checklist flags one-shot gate |
| R2 | Write-up ≤ 1,500 words, editable until deadline; drafts not judged | Secondary | Official submission requirements needed | Final write-up drafted at ≤ 1,500 words (`reports/phase-5a-final-writeup.md`) |
| R3 | ≤ 3-minute YouTube demonstration video | Secondary | Official submission requirements needed | Timed storyboard ≤ 3:00 (`reports/phase-5a-video-storyboard.md`) |
| R4 | Public Kaggle Notebook that runs end to end | Secondary | Official submission requirements needed | New notebook `notebooks/phase_5a_competition_notebook.ipynb`; owner runs on Kaggle |
| R5 | Live demo URL kept up during judging; rate limits or judge-only access allowed | Secondary (mandatory status unverified) | Official rules / submission requirements needed | Live simulation demo verified 200 OK on 2026-12-18: https://pawdividend.elasticbanana.com/ |
| R6 | Public GitHub repository when code is outside the notebook | Secondary | Official submission requirements needed | Repository private until owner release; judge README and release checklist prepared |
| R7 | Required documentation: who pays; how money reaches the rescuer; which payment steps are simulated; how the model is validated; monthly hosting + inference cost per 1,000 active users | Secondary | Official submission requirements needed | All five are explicit in the final write-up, notebook and judge README |
| R8 | Simulated / sandbox payments permitted | **Owner-confirmed** (O1) | Official Data page needed | Simulation-only safeguards locked in code, tests and ledger |
| R9 | No scraping PetFinder.my web/app/API; no copying live adoption listings | Secondary, consistent with Phase 2C audit | Official Data / Rules pages needed | No live requests made; zero competition data in runtime, notebooks, docs |
| R10 | Prior PetFinder Kaggle datasets, public external data, synthetic data permitted | Secondary | Official Data page needed | Only public-domain Austin data in the public notebook; synthetic fixtures in the app |
| R11 | Winning code open-sourced (Apache 2.0 / MIT); documentation CC BY 4.0 | Secondary | Official Rules page needed (R16 compatibility) | Repository offers MIT (code) + CC BY 4.0 (docs) |
| R12 | Team size up to 5 | Secondary | Official Rules page needed | Single-owner entry as recorded |
| R13 | Deadline ~2027-02-28 23:59 UTC; entry/merger 2027-02-21; results 2027-04-30 | Secondary; verify in owner's timezone | Official Overview/Timeline needed | Owner action; not relied on for scheduling |
| R14 | Prizes: $20k / $10k / $5k plus three $5k category prizes | Secondary | Official Overview needed | Not a requirement; used only for category positioning |
| R15 | Rubric: 30 DS/modelling · 30 effectiveness · 20 function/experience · 10 cost · 10 docs+video; 0–4 ratings | Secondary (organizer announcement transcription) | Official Evaluation page needed for exact wording | Rubric review uses the working weights and labels them secondary (`reports/phase-5a-rubric-review.md`) |
| R16 | Winner agreement / licence obligations | **Assumed — not verified** | Official Rules needed | Owner must confirm compatibility with MIT / CC BY 4.0 before submission |
| R17 | Eligibility (global per Kaggle rules) | **Assumed** | Official Rules needed | Owner confirmation |
| R18 | Attached private notebooks/datasets become public after deadline | Secondary | Official submission requirements needed | Notebook attaches only the two public-domain Austin CSVs |
| R19 | Video is used to screen a shortlist before technical review | Secondary | Official Evaluation/Judges needed | Storyboard front-loads the working product and problem in the first 20 seconds |

## 4. Deliverables the drafts map to

| Submission artifact (working plan) | Phase 5A draft | Owner action before submission |
|---|---|---|
| Kaggle Writeup (≤ 1,500 words) | `reports/phase-5a-final-writeup.md` | Fill repository/notebook/video links; paste into the single Writeup; recount words |
| Public reproducible notebook | `notebooks/phase_5a_competition_notebook.ipynb` | Attach the two Austin CSVs to a **private** Kaggle dataset; Restart & Run All; confirm 0.7372 / 0.2050; save version; make public at submission |
| ≤ 3-minute video | `reports/phase-5a-video-storyboard.md` | Record against https://pawdividend.elasticbanana.com/; upload Unlisted first; public/listed at submission as Rules require |
| Hosted demo | No new artifact (live URL already up) | Keep up during judging; re-verify `/api/health`; optionally re-run `scripts/48_production_browser_acceptance.py` |
| Public repository | `reports/phase-5a-judge-readme.md` + `reports/phase-5a-public-release-checklist.md` | Complete the checklist; make the repository public only at submission; replace root README with the judge README if approved |
| Cover image + screenshots | Existing `src/pawdividend/static/social-card.png`, `artifacts/public/phase4_production_screenshots/` | Select and upload per submission requirements |

## 5. What must be settled before submission

1. **Save the official pages** (pages 1–5 minimum; 6–8 if present) and run `scripts/36_verify_competition_archive.py` until `ARCHIVE COMPLETE`.
2. **Resolve R1** (one submission per team vs any daily limit) and **R16** (winner agreement / licence obligations) from the saved Rules page; record the answer here.
3. **Confirm R13** deadline in the owner's timezone, **R17** eligibility, and **R5** whether a hosted URL is mandatory.
4. **Confirm the exact rubric wording and weights** (R15) from the saved Evaluation page; update the rubric review if wording differs.
5. **Confirm whether a simulation-only interactive demo with rules-based welfare funding + an advisory comparator satisfies "ML does meaningful work"** (organizer clarification if not stated).
6. **Confirm special-award criteria** (Tracks & Awards) before claiming any category.

Until items 1–4 are done, every requirement in the working plan above stays **secondary / owner-confirmed / assumed**, and no submission occurs.
