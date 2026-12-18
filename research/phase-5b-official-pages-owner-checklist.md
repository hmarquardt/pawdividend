# Phase 5B — owner-assisted official competition pages checklist

**Date:** 2026-12-18 · **Status:** official text still not retrievable from this environment. **This checklist tells the owner exactly which pages to open, which files to save, where to put them, what text matters, and how to record the answer to the open AI-eligibility question.**

Nothing here is a new requirement invented by the project. Every row is an open question that must be answered from the official Kaggle text; where no official text exists yet, the assumption stays marked as an assumption.

## 1. What this environment could and could not retrieve (2026-12-18)

| Route | Result |
|---|---|
| Kaggle web pages — `/overview`, `/overview/evaluation`, `/overview/judges`, `/overview/tracks-and-awards`, `/rules`, `/data`, `/overview/submission-requirements`, discussion `765979` | HTTP 200 but identical **5,963–6,013-byte JavaScript shells**; only the title `PetFinder.my - AI Fur Good \| Kaggle` is present |
| Kaggle public API `/api/v1/competitions/list?search=petfinder` | **HTTP 401 Unauthenticated** |
| Local Kaggle credentials | `~/.kaggle` does not exist — no signed-in token available |
| `https://www.petfinder.my/AIFurGood` | **HTTP 403 Forbidden** |
| Previously saved official files | **None** — `research/competition-official/archive_manifest.json` reports `complete: false`; `scripts/36_verify_competition_archive.py` prints `ARCHIVE INCOMPLETE` |

So: **verified (primary) = nothing.** Owner-confirmed from 2026-12-17 remain the only non-secondary statements (simulated payments permitted — O1; one submission per team — O2). Everything else stays secondary/assumed.

## 2. Direct URLs, saved filenames and destination

Signed in to Kaggle as the submitting account, open each URL, then **Save Page As → Webpage, Complete** (or print to PDF *and* copy the visible text into an `.html` file). Save into `/Users/hmarquardt/aifurgood/research/competition-official/` using the exact filename so `scripts/36_verify_competition_archive.py` recognises it.

| # | Page | Direct URL | Save as (exact) | Required? | Checked by script 36? |
|---|---|---|---|---|---|
| 1 | Overview | https://www.kaggle.com/competitions/petfinder-ai-fur-good/overview | `official-overview.html` | Yes | Yes (`submission`, `deadline`) |
| 2 | Submission Requirements | https://www.kaggle.com/competitions/petfinder-ai-fur-good/overview/submission-requirements | `official-submission-requirements.html` | Yes | Yes (`writeup`, `notebook`, `video`) |
| 3 | Data | https://www.kaggle.com/competitions/petfinder-ai-fur-good/data | `official-data.html` | Yes | Yes (`data`) |
| 4 | Rules | https://www.kaggle.com/competitions/petfinder-ai-fur-good/rules | `official-rules.html` | Yes | Yes (`eligib`, `team`) |
| 5 | Evaluation | https://www.kaggle.com/competitions/petfinder-ai-fur-good/overview/evaluation | `official-evaluation.html` | Yes | Yes (`criteria`) |
| 6 | Judges (if shown) | https://www.kaggle.com/competitions/petfinder-ai-fur-good/overview/judges | `official-judges.html` | If the tab exists | No — record in notes |
| 7 | Tracks & Awards (if shown) | https://www.kaggle.com/competitions/petfinder-ai-fur-good/overview/tracks-and-awards | `official-tracks-awards.html` | If the tab exists | No — record in notes |
| 8 | Discussion / clarifications | https://www.kaggle.com/competitions/petfinder-ai-fur-good/discussion/765979 · `/768679` · `/768803` · `/768581` (URLs surfaced by public search; **not verified** — open them signed in) | `official-discussion-<id>.html` | If they are organizer clarifications or rules | No — record in notes |
| 9 | PetFinder.my announcement | https://www.petfinder.my/AIFurGood | `owner-announcement.pdf` | Optional (403 to tooling) | No — record in notes |

**Notes on saving:**
- Kaggle renders pages client-side; a plain `curl` save captures only the JavaScript shell. Use a real signed-in browser and confirm the saved file contains visible competition text (a quick check: search the saved `.html` for a word from the page, not just the title).
- If *Save Page As* fails on a tab, select the visible page text, copy it, and paste it into a file named as above wrapped in `<pre>…</pre>` so `scripts/36` can read it.
- After saving, run: `cd /Users/hmarquardt/aifurgood && .venv/bin/python scripts/36_verify_competition_archive.py`. It should print **`ARCHIVE COMPLETE`**. If a saved page fails a script phrase check because official wording differs, record the actual wording in `research/competition-official/owner-findings.md` — do not edit the script or fake a phrase.

## 3. Exactly what text is needed, page by page

Use Ctrl-F on each saved page and capture the passages below verbatim into `research/competition-official/owner-findings.md` (template in §5).

| Page | Capture these passages / confirm these points |
|---|---|
| **Overview** | Full task description (what entrants are asked to build); timeline with dates and timezone; prizes and category awards; submission summary; any sentence that mentions AI, ML, data, or simulation |
| **Submission Requirements** | Complete list of required artifacts (write-up, notebook, video, live demo, repository); exact **write-up word limit**; exact **video duration limit**; notebook/repository/demo rules; the documentation questions (who pays, money flow, simulated steps, model validation, cost per 1,000 active users); submission limit / withdrawal rules; what happens to private notebooks and datasets |
| **Data** | Permitted data sources; prohibited data/actions; the exact sentence on **sandbox or simulated payments** (to move O1 from owner-confirmed to verified); statements about external data, synthetic data, model weights/embeddings; any **AI/ML requirement** wording |
| **Rules** | Eligibility; team size; submission limit (**R1**: one per team vs any daily limit); IP and open-source licence requirement; **winner obligations / licence** (R16); requirement that winners make entries available; private attachments; addenda and incorporation of other pages |
| **Evaluation** | Exact rubric criteria names and weights; rating scale (e.g. 0–4); screening/shortlist process; judging process; **any wording about AI/ML being required or scored** |
| **Judges** (if present) | Who judges; how they score; whether judge-only access/rate limits are allowed |
| **Tracks & Awards** (if present) | Special-award criteria and obligations (e.g. low-cost deployment, community activity, paid digital feature); whether multiple awards are possible |
| **Discussions** | Organizer clarifications, deadline notices, and any ruling on: simulation-only demos, welfare rules + research notebook, or AI use |

## 4. The AI-eligibility question (read this before saving)

**Question to resolve from the official text:** *Does the competition require AI/ML to directly influence fundraising decisions, or does a research-informed, advisory-only use of AI satisfy eligibility and scoring?* No official sentence stating either position has been retrieved; we do not assume one.

**What PawDividend currently is (for comparison against the official wording):**

- **Funding decisions** — documented-care rules + human charity-operator approval + sponsor consent + capped 1:1 matching + reversion grants; **no fitted model decides money**; the notebook's separation check asserts that adding a model score does not change allocation.
- **Deployed AI** — an advisory Austin Animal Center comparator shown beside the documented-care signal: **AUROC 0.7372, Brier 0.2050** on unseen 2021–2022 animals; pure Python; abstains on missing inputs; UI label “Research comparison only: it never sets eligibility, priority or funding”; not a Malaysian probability.
- **Research-only models** — Phase 0B PetFinder.my adoption-difficulty (QWK 0.4150 / AUROC4 0.7746) and Pawpularity (RMSE 18.1927 vs 20.7307 baseline) results, plus the donor-targeting null result (all Holm p = 1.0) and Austin external validation; restricted data is not public and no clean rerun is claimed (SCI-01).

**Search terms to use on every saved page** (case-insensitive): `artificial intelligence`, `AI`, `machine learning`, `ML`, `model`, `modeling`, `algorithm`, `data science`, `must`, `required`, `should`, `evaluate`, `criteria`, `scoring`, `track`, `submission`, `simulat`.

**How to interpret what you find:**

| If the official text says… | What it means for PawDividend | Action |
|---|---|---|
| **A.** AI/ML is encouraged, or required only in the analysis/notebook/modelling part | Current design fits: deployed advisory comparator + reproducible notebook + research record | Record the quote; no product change; keep the AI-boundary framing |
| **B.** The solution must use AI/ML “meaningfully” in the product, without specifying that it decides money | Current design arguably fits (advisory comparator is visible in the product and validated). Do not overstate; say the model advises and rules decide | Record the quote; reinforce the write-up and judge README; ask the organizer for written confirmation if the wording is ambiguous |
| **C.** AI/ML must directly determine funding, allocation, eligibility or ranking | Current design does **not** match that requirement as written. **Do not change production code** (feature freeze). Stop and escalate | Owner decides: seek organizer clarification in the discussion; treat as an eligibility risk; any redesign would be a separate, explicitly authorised phase |
| **D.** The official text is silent | No requirement either way; do not invent one | Record “silent — assumption”; ask the organizer before submitting if possible |

**No official wording found = unresolved.** Until a saved page answers this, every competition-facing document continues to describe the AI boundary honestly and does not claim compliance with an unverified requirement.

## 5. Recording template (paste into `research/competition-official/owner-findings.md`)

```markdown
# Owner findings from signed-in Kaggle pages

Date (UTC): YYYY-MM-DD
Kaggle account used: (initials only; no credentials)
Pages saved: official-overview.html, official-submission-requirements.html, official-data.html, official-rules.html, official-evaluation.html [, optional pages]
Archive verification: `scripts/36_verify_competition_archive.py` → ARCHIVE COMPLETE (yes/no)

## R1 — submission limit
- Page/URL: 
- Exact quote: “…”
- Decision: 

## R16 — winner obligations / licence
- Page/URL: 
- Exact quote: “…”
- Decision (MIT + CC BY 4.0 compatible?): 

## R13 — deadline and timezone
- Page/URL: 
- Exact quote: “…”
- Owner local deadline: 

## R15 — rubric wording and weights
- Page/URL: 
- Exact quote: “…”
- Differences from the working weights (30/30/20/10/10): 

## R17 / R5 — eligibility and hosted demo requirement
- Page/URL: 
- Exact quote: “…”
- Decision: 

## AI eligibility question (the key one)
- Question: Does AI have to directly influence fundraising decisions, or does advisory AI satisfy eligibility?
- Page/URL: 
- Exact quote: “…”
- Interpretation: A / B / C / D (from research/phase-5b-official-pages-owner-checklist.md §4)
- Decision and next step: 

## Other notes
- Simulation-only acceptance: 
- Special award criteria: 
- Private notebook/dataset disclosure: 
- Owner initials / date: 
```

## 6. Steps to complete this checklist

1. In a signed-in browser, open the five required URLs in §2; save them with the exact filenames into `research/competition-official/`.
2. Open `overview/judges`, `overview/tracks-and-awards`, and any organizer discussion threads; save them if they exist and contain rules/clarifications (filenames in §2).
3. Search each page with the terms in §4 and copy the relevant passages into `research/competition-official/owner-findings.md` using the §5 template. Record the **AI-eligibility** answer explicitly.
4. Run `cd /Users/hmarquardt/aifurgood && .venv/bin/python scripts/36_verify_competition_archive.py`. Confirm **`ARCHIVE COMPLETE`**; commit the saved pages and manifest locally (private repository).
5. Update `research/phase-5a-competition-requirements.md` rows R1, R2, R3, R4, R5, R13, R15, R16, R17 with the confirmed wording and mark each `verified (primary)`.
6. Reply to the owner review package with the AI-eligibility interpretation (A/B/C/D). If C, stop and schedule a separate decision; do not change frozen product code.

## 7. Open assumptions until this checklist is completed

| Assumption in Phase 5A/5B drafts | Status |
|---|---|
| Simulated/sandbox payments are permitted | Owner-confirmed (O1), official sentence still required |
| One submission per team | Owner-confirmed (O2), conflicted with a non-authoritative tracker; official Rules needed |
| Write-up ≤ 1,500 words; video ≤ 3 minutes; public notebook; live demo URL; public repository | Secondary only — conservative working plan; confirm exact wording and limits |
| Rubric weights 30/30/20/10/10 | Secondary only — confirm criteria names and scale |
| Advisory-only AI satisfies eligibility | **Unresolved — the subject of §4** |
| Deadline 2027-02-28 23:59 UTC; entry 2027-02-21 | Secondary only — confirm in the owner's timezone |
| Winner obligations compatible with MIT + CC BY 4.0 | Assumed — confirm from Rules |
