# Competition verification record (Phase 2C)

**What is authoritative.** The Kaggle competition pages (Overview, Data, Evaluation, Judges, Rules, Tracks & Awards, Submission Requirements) are the controlling text. This reviewer/environment still cannot read them (signed-in pages). The register below distinguishes three sources:

1. **Owner-supplied statements** relayed through ChatGPT on 2026-12-17 (recorded here verbatim as statements; the original page text has **not** been saved locally yet).
2. **Organizer announcement transcription** already in `research/competition-compliance-checklist.md` (dates, deliverables, judging categories).
3. **Third-party tracker (Tavondo)** — corroboration only, never authoritative.

## 1. Owner-supplied statements (2026-12-17)

| # | Statement | Effect | Confidence |
|---|---|---|---|
| O1 | The **Data description explicitly permits sandbox or simulated payments.** | Removes the Phase 2A/2B concern that a simulation-only interactive demo is ineligible. PawDividend's locked simulation mode is compliant on this point. | Owner-supplied; local copy of the page **still required** |
| O2 | The **Competition Rules explicitly limit each team to one submission.** | The third-party tracker's "up to 5 submissions a day" **must not be used**. Submission is a single, final shot: every artifact (notebook, demo URL, write-up, video, repository) must be right at first submission. | Owner-supplied; local copy still required |

**Action for the owner:** export/save the actual Competition Rules and Data page text into `research/competition-owner-supplied/` (or paste into `research/competition-official-rules.md`) so the project cites the primary source rather than a paraphrase.

## 2. Reconciled position on "simulated payments" vs the full demonstration

- **Uncertainty about simulated payments: resolved** by O1 (subject to primary source).
- **Uncertainty that remains:** (a) whether a hosted demo URL is mandatory or whether a runnable notebook plus local instructions satisfies "working digital fundraising system"; (b) whether a **rules-based welfare engine** satisfies the stated expectation that the system's ML "does meaningful work" — PawDividend now also serves an independently validated Austin advisory comparator (AUROC 0.7372 / Brier 0.2050 on unseen animals, exported as a pure-Python artifact), which is the strongest defensible answer available without restricted weights; (c) special awards (community activity, paid features); (d) exact winner IP/licence obligations; (e) whether public repository and notebook must be licensed under a specific licence.

## 3. Deliverables stated in the organizer announcement (transcription)

Up to 1,500-word write-up; cover and product screenshots; YouTube walkthrough ≤ 3 minutes; a runnable public Kaggle notebook; a working demo kept available through judging; a public GitHub repository when app code lives outside the notebook. Dates: registration opens 2026-12-15, team merger and entry 2027-02-21, submission 2027-02-28, results 2027-04-30 (all 23:59 UTC unless stated). **Verify against the actual Kaggle Timeline before relying on any date.**

## 4. Winner obligations to reconcile before release

- Winner entries are made available to PetFinder.my, shelters and rescuers (announcement wording). The exact licence, delivery mechanism and support obligations must come from the signed Rules.
- PawDividend's repository offers MIT (code) and CC BY 4.0 (docs). A winner licence request could be broader or narrower; the owner must confirm compatibility before submission, because with one submission per team there is no second attempt.

## 5. Data restrictions and what PawDividend does about them

- No live PetFinder.my site or app queries; no competition images, identifiers or text in the app; no competition-trained weights in the deployment tree; all competition artifacts remain `.gitignore`d under `data/` and `artifacts/private/`. Enforced by `doc/release-allowlist.md`, `scripts/30_build_release_artifact.py`, `scripts/31_verify_release_candidate.py` and tests.
- The deployed advisory model derives solely from City of Austin public-domain records.

## 6. Still missing — authoritative sections the owner should provide

| Section | Why it matters | Status |
|---|---|---|
| Kaggle **Overview** | Prizes, submission summary, exact task framing | Not locally saved |
| Kaggle **Data** | Dataset terms; permitted data sources | Owner-supplied summary only (O1) |
| Kaggle **Evaluation** | Rubric text, weights, rating definitions | Announcement transcription only |
| Kaggle **Judges** | Who scores and how | Unknown |
| Kaggle **Rules** | Eligibility, team, entry, IP, winner obligations, addenda | Owner-supplied summary only (O2) |
| **Tracks & Awards** | Special-award criteria and obligations | Unknown |
| **Submission Requirements** | Required artifacts, notebook/demo/repo requirements, deadlines | Partly known from announcement |
