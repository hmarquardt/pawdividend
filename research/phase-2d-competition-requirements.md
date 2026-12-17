# Phase 2D — competition requirements: verified, secondary and assumed

Status date: 2026-12-17. Authoritative Kaggle pages could **not** be retrieved from this environment (JavaScript-only responses; see `research/competition-official/README.md`). Nothing below marked *secondary* or *assumed* should be treated as settled until the owner saves the official pages and `scripts/36_verify_competition_archive.py` reports `ARCHIVE COMPLETE`.

## Verification scale

- **Verified (primary)** — read from Kaggle's own page content in this repository or signed-in browser. Currently: none saved.
- **Owner-confirmed** — stated by the owner in Phase 2C and recorded in `research/phase-2c-competition-verification.md`.
- **Secondary** — reproduced by a third-party tracker; plausible but unconfirmed.
- **Assumed** — our working plan; not stated by any source.

## Requirement matrix

| # | Requirement | What we believe | Status | Source |
|---|---|---|---|---|
| R1 | Submission unit | One Kaggle Writeup per team (owner) — third-party tracker says up to 5/day | **Owner-confirmed**, conflict open | Phase 2C record vs Tavondo |
| R2 | Write-up length | ≤ 1,500 words, editable until deadline | Secondary | AIContest |
| R3 | Video | ≤ 3-minute YouTube demonstration video | Secondary | AIContest |
| R4 | Notebook | Public Kaggle Notebook that runs end to end | Secondary | AIContest, Tavondo |
| R5 | Hosted demo | Live URL kept up during judging; rate limits or judge-only access allowed | Secondary | AIContest |
| R6 | Repository | Public GitHub repo when code is not in the notebook | Secondary | AIContest |
| R7 | Required documentation | Who pays, how money reaches the rescuer, which payment steps are simulated, how the model is validated, monthly hosting + inference cost per 1,000 active users | Secondary | AIContest |
| R8 | Payments | Simulated/sandbox payments permitted | **Owner-confirmed** + Secondary | Phase 2C record; AIContest |
| R9 | Data restriction | No scraping PetFinder.my web/app/API; no live adoption listings | Secondary (consistent with Phase 2C audit) | AIContest |
| R10 | Permitted data | Prior PetFinder Kaggle datasets, public external data, synthetic data | Secondary | AIContest, Tavondo |
| R11 | Licences | Winning code open-sourced (Apache 2.0/MIT); docs CC BY 4.0 | Secondary | AIContest |
| R12 | Team size | Up to 5 | Secondary | both |
| R13 | Deadline | ~2027-02-28 23:59 UTC (trackers differ by hours) | Secondary | both |
| R14 | Prizes | $20k / $10k / $5k plus three $5k category prizes | Secondary | AIContest |
| R15 | Rubric | 30 DS/modelling · 30 effectiveness · 20 function/experience · 10 cost · 10 docs+video | Secondary | AIContest |
| R16 | Winner agreement | Unknown; likely a separate winner licence/agreement | **Assumed — not verified** | — |
| R17 | Eligibility | Open globally per Kaggle rules | **Assumed** | — |
| R18 | Private notebook/dataset disclosure | Attached private notebooks/datasets become public after deadline | Secondary | AIContest |

## What this means for PawDividend

- The **working plan is unaffected**: ≤1,500-word write-up, ≤3-minute video, public notebook, hosted demo, public repo, MIT + CC BY 4.0, simulated payments, synthetic data. All of those appear in at least one secondary source and none conflicts with the owner's Phase 2C record.
- Two items **must be resolved from the official text before submitting**: R1 (one submission vs five per day) and R16 (winner agreement). Both are owner actions in `reports/phase-2d-owner-checklist.md`.
- R17 (eligibility) and R13 (deadline) affect timing only, not content; confirm when saving the pages.

## Official text expected to answer each open item

| Open item | Page that should answer it |
|---|---|
| Submission limit and withdrawal | `official-rules.html`, `official-submission-requirements.html` |
| Winner obligations / licence | `official-rules.html` |
| Eligibility, team, jurisdictions | `official-rules.html` |
| Exact rubric wording | `official-evaluation.html` |
| Data terms | `official-data.html` |
| Dates | `official-overview.html` |
