# Phase 6F — official competition requirements reconciliation (authenticated Kaggle access)

**Date:** 2026-12-18 · **Status:** reconciled against official pages retrieved with the owner-authorised Kaggle session. **Nothing is submitted, published or made public in this phase.**

**Authoritative source (saved):** `research/competition-official/kaggle-competition-pages-2026-12-18.json` — retrieved **2026-12-18T23:17:41Z** through the authenticated Kaggle Python API (`competition pages`), competition **`petfinder-ai-fur-good`** (`https://www.kaggle.com/competitions/petfinder-ai-fur-good`), pages: `Description`, `Timeline`, `Submission Requirements`, `data-description`, `Evaluation`, `rules`, `abstract`, `tracks-and-awards`, `judges`. Secondary trackers are **not** relied on; the earlier mobile organizer rubric (`research/competition-official/authoritative-rubric-2026-12-18.md`) is consistent.

## 1. What the official pages say (direct requirements)

### 1.1 Timeline (official Timeline page)

| Milestone | Date |
|---|---|
| Start | **2026-12-15** |
| **Final Submission Deadline** — “All Writeups, attached Notebooks, and live demo links must be submitted and stay online through judging.” | **2027-02-28, 23:59 UTC** |
| Anticipated winners announcement | 2027-04-30 (judging period may change) |

Source: `Timeline` page. Deadline at 11:59 PM UTC unless otherwise noted.

### 1.2 Submission mechanics (official Submission Requirements page)

- Entry is **one Kaggle Writeup** per team, **up to 1,500 words**, submitted before the deadline; can be unsubmitted, edited and resubmitted until the deadline; **unsubmitted drafts are not judged**.
- **Official note:** any **private Kaggle Notebook or dataset attached to the Writeup becomes public automatically after the deadline**.
- **Required attachments:**
  1. **Media Gallery** — cover image, product screenshots, and a **YouTube walkthrough video of 3 minutes or less**.
  2. **Public Kaggle Notebook** — the reproducible data-analysis/ML notebook attached under **Project Files**.
  3. **Public Project Link** — the live working digital fundraising system (must stay online through judging; gated/judge-only access allowed to protect paid API costs) **plus the public GitHub repository if system code lives outside the Kaggle Notebook**.
  4. **Project Writeup** must explain: who pays and how money reaches PetFinder.my / shelters / rescuers; **which payment or sponsor hooks are simulated**; how the model was validated in the Notebook; and **estimated monthly hosting plus inference cost per 1,000 active users relative to expected funds raised**.
- **Demo access & credentials:** Writeup and attached Notebooks become public after the deadline → **never include API keys, passwords or private credentials**. Recommended: keep the live demo publicly accessible with rate limits/hard caps. If judge-only credentials are needed: put them in a separate private notebook shared with **Mongrel Jedi (andykoh)** and **Martyna Plomecka (martynaplomecka)** as collaborators; link it in the Writeup, do **not** attach it (attached notebooks become public).

### 1.3 Eligibility (official Evaluation page)

To be scored, the submission must:
1. Link a working digital fundraising system judges can test on fresh inputs (paid-API systems may use a video + gated/judge-only link).
2. Attach a **public Kaggle Notebook that runs end to end** containing the analysis/model behind the system. **“Websites or apps with no data science or machine learning behind them are not eligible.”**
3. Be **purely digital fundraising** (no physical merchandise, warehousing or delivery logistics) and **never scrape or query the live PetFinder.my website or app**.
4. Be a **Kaggle Writeup (≤ 1,500 words)** before the deadline including a **demo video ≤ 3 minutes** and an **estimate of hosting and inference costs per 1,000 users versus expected funds raised**.

### 1.4 Scoring rubric (official Evaluation page)

| Category | Weight | Official criterion (abridged) |
|---|---:|---|
| Data Science & Modeling | **30%** | ML solves a real part of the product rather than being bolted on; notebook shows sound validation, sensible baselines and honest error analysis |
| Impact & Viability | **30%** | Can raise meaningful funds in practice; viable path from user activity to funding; realistic reasons for users/pet owners/sponsors to pay; practical safeguards against bots/abuse |
| Functionality & User Experience | **20%** | Works reliably on new inputs; intuitive UX; connects cleanly to the model/analysis in the notebook; handles edge cases |
| Operating Cost & Margin | **10%** | Affordable for PetFinder.my, shelters and individual rescuers; judges compare hosting + inference cost per 1,000 users against expected funds raised; **cheap classical models, cached outputs and client-side inference generally score higher than expensive API chains** |
| Writeup & Demo Video | **10%** | Clear problem, method, costs, validation results, limitations; straightforward demo video ≤ 3 min; flashy editing earns no extra points |

Scoring: each category 0–4 (4 excellent … 0 fail), scaled to the weight.

**Judging process (official):** reviewers **first screen all eligible entries on their demo videos** (how clearly each shows a working system) and **shortlist the Top 100** for technical checks; shortlisted entries are scored across all five categories. **Consequence: the video is the screening gate — the working product, problem and why it matters must be obvious within the first minute.**

### 1.5 Rules page (official `rules`)

- **Team size** max 5; **one (1) submission per team**; no multiple Kaggle accounts.
- **Prizes:** total US$50,000 — Main Track $35,000 ($20,000 / $10,000 / $5,000) + Category Awards $15,000 (**Budget Deployment**, **Community Engagement**, **Premium Feature**, $5,000 each).
- **Winner licence:** “Open Source License (OSI-approved license such as Apache 2.0 or MIT for code, and CC BY 4.0 for written documentation)”. Our code is **MIT** (`LICENSE`) and documentation **CC BY 4.0** (`LICENSE-DOCS`) — compatible. Source for code and the web/mobile application must be licensed for winners (input data/pretrained models with incompatible licences may be excluded).
- **Data Access and Use:** “**Competition Use and Non-Commercial & Academic Research**”. No transmission of competition data to unauthorised persons. No private code/data sharing outside teams during the competition. Scraping/automated requests to PetFinder.my prohibited (also on the Data page: do not copy live listing data; any submission that does so is disqualified).
- **Data page:** starter datasets optional — PetFinder.my Adoption Prediction (14,993 profiles) and Pawpularity (9,912 photo records); external public datasets and documented synthetic data allowed; **live payment processing is not required — use sandbox or simulated payments**; synthetic member/rescuer/shelter profiles allowed.

## 2. Requirement-by-requirement status for PawDividend

| # | Official requirement | PawDividend state (2026-12-18) | Status |
|---|---|---|---|
| 1 | Live working system judges can test on fresh inputs, online through judging | https://pawdividend.elasticbanana.com/ — deployed revision `06cb9ab6`, `sandbox_simulated_only`, `live_fundraising_enabled: false`, disposable per-session workspaces, no credentials required | **Met** |
| 2 | Public Kaggle Notebook that runs end to end, attached under Project Files | https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release — private now; executed on Kaggle CPU, internet off, **version 2 COMPLETE**, 0 cell errors, 8 figures, 16/16 checksums, 0.0 metric discrepancy vs Phase 6B, retrained artifact identical to deployed model | **Ready — make public at submission** |
| 3 | Dataset used by the notebook must be attachable/public | https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release — private now; snapshot **v1.1.0** (sanitized raw columns, 16 files, 47.7 MB), licences + attribution documented | **Ready — make public at submission** |
| 4 | Purely digital fundraising; no scraping PetFinder.my | Simulation-only sponsor-matched fundraising; no live requests to PetFinder.my ever made; no competition records in repo/notebook/dataset | **Met** |
| 5 | Kaggle Writeup ≤ 1,500 words incl. who pays / money flow / simulated hooks / validation / cost per 1,000 users vs expected funds | `reports/phase-5a-final-writeup.md` (final Phase 6F revision; word count verified < 1,500 under `wc -w`) | **Ready — paste at submission** |
| 6 | YouTube demo video ≤ 3 minutes in the Media Gallery | Approved candidate **2:55.10** (`~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4`, 1920×1080, captions, SRT) — not yet uploaded | **Ready — owner upload** |
| 7 | Cover image + product screenshots in Media Gallery | `~/pawdividend-video/out/pawdividend-contact-sheet.png`, `artifacts/public/phase6c_production_screenshots/` (22 PNGs), YouTube thumbnail prepared | **Ready — owner upload** |
| 8 | Public GitHub repository (code outside the notebook) | `hmarquardt/pawdividend` — **private** now; judge-facing README prepared as root README; CI-free; MIT + CC BY 4.0 | **Ready — owner makes public** |
| 9 | No credentials/API keys in Writeup or attached Notebook | Verified by test suite (`KAGGLE_API_TOKEN`, `kaggle.json`, `api_token` absent) and `scripts/31_verify_release_candidate.py` leak scan | **Met** |
| 10 | Video is the screening instrument (Top-100 shortlist) | Film leads with problem → product → live planner; product demonstration is the longest section (~66 s) | **Met (on approval)** |

## 3. Conflicts and how they were resolved

| Question | Official answer | Decision |
|---|---|---|
| Must the notebook already be public to attach it? | Eligibility says “Attach a **public** Kaggle Notebook”; the Submission page also notes an attached **private** notebook/dataset becomes public automatically after the deadline | Keep the notebook and dataset **private during verification** (as the owner instructed). **At submission**, make the notebook and dataset public (owner authorisation) and attach the notebook under Project Files. Either path satisfies the note; making them public at submission avoids any ambiguity and lets judges run immediately. |
| One submission or many? | Rules: “Each team may submit one (1) submission only”; Submission page: unsubmitted drafts are not judged, Writeup can be edited/resubmitted until deadline | **Single final Writeup**, edited only by the owner; draft saves before submission are not judged. |
| Video length | Submission Requirements and Evaluation: “3 minutes or less” | Approved film is **2:55.10** — compliant; no runtime change needed. |
| Word limit | 1,500 words (Writeup) | `reports/phase-5a-final-writeup.md` kept below 1,500 words (`wc -w`); links and cost estimate included. |
| Attach competition data to the notebook? | Optional starter datasets; attaching restricted data is authorised within Kaggle | **Not attached** (`competition_sources: []`); the notebook uses clearly labelled previously computed aggregate counts for PetFinder.my exploration. No competition data is redistributed in the dataset/repo. |
| Judge-only credentials needed? | Only if the demo has login; otherwise keep demo public | Demo is **public with no credentials**; no private judge notebook is required. |
| Winner licence | OSI-approved (Apache 2.0 / MIT) for code; CC BY 4.0 for documentation | `LICENSE` = **MIT** (Hank Marquardt / Elastic Banana); `LICENSE-DOCS` = **CC BY 4.0**; exclusions listed in `THIRD_PARTY_NOTICES.md` — compatible. |
| Dataset licences for redistribution | Rules require winner-source licensing; dataset must be legally redistributable | Dataset contains only Austin (public domain), Long Beach (CC BY 4.0, attributed), Louisville (PDDL 1.0) and Karlan–List (CC0 1.0) plus project MIT/CC BY 4.0 artifacts; Sonoma/Dallas raw records and PetFinder.my records excluded; raw columns privacy-sanitized (v1.1.0). |
| Prizes & category positioning | $50k total; Main Track, plus Budget Deployment / Community Engagement / Premium Feature awards | Not a submission requirement; relevant positioning: low-cost classical model + open source + documented adoption toolkit. |

## 4. Remaining owner-only actions before submission

1. Decide the release (repository, dataset, notebook visibility) — **not changed in Phase 6F**.
2. Upload the approved film as an unlisted YouTube video (≤ 3 min) and add the URL to the Writeup.
3. Create the single Kaggle Writeup, paste the final text, and attach: notebook (Project Files), live demo URL, GitHub URL, video URL, cover image and screenshots.
4. Press **Submit** before **2027-02-28 23:59 UTC**.

The ordered checklist with commands is `reports/phase-6f-release-and-submission-checklist.md`.
