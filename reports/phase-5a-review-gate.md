# Phase 5A review gate — competition strategy and submission preparation

**Date:** 2026-12-18 · **Status: STOPPED AT THE PHASE 5A REVIEW GATE.** All draft submission artifacts are ready for owner review. **No repository publication, no Kaggle submission, no expense, no new account, no live fundraising and no production functionality change.**

PawDividend passed owner acceptance; Phase 4.1 is closed and feature development is frozen. Phase 5A prepared the competition strategy and submission package only.

## 1. Deliverables

| # | Requested | Artifact(s) | State |
|---|---|---|---|
| 1 | Consolidate and verify official Kaggle requirements; identify owner-assisted pages; trackers not authoritative | `research/phase-5a-competition-requirements.md`; updated `research/competition-official/README.md`; `archive_manifest.json` | Done. Official pages still unsavable without a signed-in browser (re-checked 2026-12-18); owner-assisted page list and filenames specified; trackers explicitly demoted to non-authoritative |
| 2 | Review complete research history and implementation against the judging rubric; strongest evidence and positioning weaknesses | `reports/phase-5a-rubric-review.md` | Done. Rubric category analysis, Phase 2A gaps → Phase 5A status, ranked differentiators, weakness/mitigation table, claims discipline |
| 3 | Final competition write-up (humanitarian problem, research findings, AI's actual role, sponsor matching, equitable allocation, financial accountability, open-source adoption) | `reports/phase-5a-final-writeup.md` | Done. **1,466 words** under the project word regex (limit 1,500); required sections present; SCI-01 limitation and no-causal-claims language included; links placeholders only |
| 4 | Reproducible Kaggle notebook with visualisations, defensible conclusions, documented limitations, no unsupported causal claims; distinguish research-only models, advisory comparison, funding logic | `notebooks/phase_5a_competition_notebook.ipynb`; `artifacts/public/phase5a_notebook_validation.json`; `artifacts/public/phase5a_notebook_figures/` (5 PNGs); updated `doc/notebook-verification-procedure.md` | Done and locally validated. 24 cells; executed end to end, 0 errors; metrics match **0.7372 / 0.2050** (unseen) and **0.7372 / 0.2042** (forward); three-layer separation; separation check proves a model score does not change allocation. Kaggle run remains owner action |
| 5 | Judge-facing README (value within 60 seconds) | `reports/phase-5a-judge-readme.md` | Done. Proposed root README at public release; includes live demo link, 60-second walkthrough, AI boundary, evidence table, limits, licence |
| 6 | Finalise deployment and adoption toolkit, including one-page marketing guide for prospective shelter and charity operators | `doc/adoption-toolkit/{README,00-deployment-quickstart,06-one-page-marketing-guide}.md`; rebuilt `adoption-toolkit.pdf` (217,002 B) and printable HTML (40,868 B) | Done. Toolkit marked finalized for Phase 5A review; operator-facing cost/ownership table added; deployment paths reflect the live Cloudflare reference deployment |
| 7 | Video narrative and timed storyboard within the official duration limit; balance emotion, evidence, working demo | `reports/phase-5a-video-storyboard.md` | Done. **2:55** target / ≤3:00 working limit (secondary; confirm); 8 timed beats, 401 spoken words (~2.3 words/s), narrative spine, claims discipline, production checklist, fallbacks, trim plan |
| 8 | Final public-release checklist: licensing, dataset exclusions, reproducibility, third-party dependencies, simulation-only safeguards | `reports/phase-5a-public-release-checklist.md` | Done. Sections A–I with current evidence, owner actions and sign-off table |

## 2. Official competition requirements — status at the gate

- **Verified (primary): none.** All five official Kaggle pages return identical 5,963–6,013-byte JavaScript shells to unauthenticated tooling (re-checked 2026-12-18); `petfinder.my/AIFurGood` returns HTTP 403. `scripts/36_verify_competition_archive.py` reports **ARCHIVE INCOMPLETE**.
- **Owner-confirmed (2026-12-17):** simulated/sandbox payments permitted (O1); one submission per team (O2, conflicting with a non-authoritative tracker's “5 a day”).
- **Secondary (non-authoritative):** write-up ≤ 1,500 words, video ≤ 3 minutes, public notebook, live demo URL, public repo, required documentation topics, rubric weights 30/30/20/10/10, dates and prizes.
- **Assumed:** winner agreement (R16), eligibility (R17); hosted-URL mandatory status.
- **Remaining owner-assisted pages:** Overview, Overview → Submission Requirements, Data, Rules, Evaluation (required five); optional Judges, Tracks & Awards, clarifications, PetFinder.my announcement if available. Exact filenames and questions each page must settle are in `research/phase-5a-competition-requirements.md` §2.2.
- **Nothing in Phase 5A treats a third-party tracker as authoritative.**

## 3. Rubric position — headline

**Strongest differentiating evidence:** (1) the negative-result pivot — no donor-targeting ML after a null result, plus consent-based reversion from the modelled counterfactual; (2) the labelled AI boundary — an openly benchmarked Austin advisory comparator (AUROC 0.7372 / Brier 0.2050 unseen; baselines shown; parity 1.3e-15; abstention; pure Python 0.038 ms) that never decides money, with a notebook that proves it; (3) the working, independently tested live simulation with atomic double-entry ledger (production browser 38/38; live validation 25/25; 12 fault-injection tests; reconciliation PASS across MYR/USD); (4) equity and accountability by design (documented-care ordering, organisation-rotation penalty, designated gifts, watermarked simulated receipts); (5) cost honesty (technical hosting ≈ $1.26/month at 1k MAU; explicit $119.03 / $66.97 labour-driven gap); (6) open-source adoption toolkit.

**Main positioning weaknesses:** official requirements unverified; no measured real fundraising or adoption outcome; “does ML do meaningful work?” if funding is rules-based; Austin model is not Malaysian; Phase 0B SCI-01 limitation; all economics are estimates; single-submission risk. Mitigations are prepared in `reports/phase-5a-rubric-review.md` §5–§6; none of the weaknesses is hidden in any draft.

## 4. Verification evidence (2026-12-18)

| Check | Result |
|---|---|
| Full test suite (final Phase 5A run) | **134 passed in 65.41 s** (exit 0) |
| Test-suite note | One earlier Phase 5A full-suite run showed **133 passed, 1 failed** in `tests/test_phase1_ui_e2e.py::test_playwright_mobile_and_desktop_journeys` (a Playwright timing race after profile creation). The same test **passed 1/1 in isolation** (7.24 s) and the full suite then passed 134/134. No production change was made — feature freeze respected; recorded rather than hidden |
| Release candidate verifier `scripts/31` | **passed: true** — 52 runtime files hash-verified, 87 files scanned, 206 restricted identifiers sampled, 0 errors |
| Git history audit `scripts/32` | **passed: true** — 417 tracked/stageable files, 0 findings; `data/`, `artifacts/private/`, `.venv/`, `dist/` ignored |
| Competition archive `scripts/36` | **ARCHIVE INCOMPLETE** (expected) — `complete: false` |
| Deployed revision `scripts/44` | **6/6** — deployed code `66a73a14` is an ancestor of HEAD `c9c6a4e5`; no runtime-allowlist file changed since deploy; later commits documentation/evidence only |
| Live demo health | `GET https://pawdividend.elasticbanana.com/api/health` → 200 `{"status":"ok","mode":"sandbox_simulated_only","live_fundraising_enabled":false}` |
| Live demo bootstrap (read-only check) | 3 campaigns, 19 needs; **Kopi (Fictional)** — Hind-limb fracture surgery, target RM 850, funded RM 200, **RM 650 remaining** — matches the storyboard |
| Notebook execution | `nbconvert --execute` exit 0, 0 cell errors, 5 figures; **0.7372 / 0.2050** unseen; **0.7372 / 0.2042** forward; `matches_expected_within_0.002: true`; separation check printed `False` |
| Notebook validation file | `artifacts/public/phase5a_notebook_validation.json`; figures in `artifacts/public/phase5a_notebook_figures/` |
| Adoption Toolkit printable rebuild | `scripts/34` exit 0 — HTML 40,868 B; PDF 217,002 B |
| Write-up limit | 1,466 words (project regex; same method as `tests/test_phase2d_readiness.py`); test tokens present |
| Storyboard timing | 8 beats summing to 175 s (2:55); 401 spoken words ≈ 2.29 words/s |

**Evidence artifacts refreshed by running the verification scripts:** `artifacts/public/phase2c_git_history_audit.json`, `artifacts/public/phase3_revision_state.json`, `research/competition-official/archive_manifest.json`.

## 5. Production freeze — what changed and what did not

- **Production application code, tests, templates, static assets, ledger, API and deployed revision: untouched.** `scripts/44` confirms no runtime-allowlist file changed since the deployed commit `66a73a14`.
- **Changed / added in Phase 5A:** documentation (`research/`, `reports/`, `doc/`), the new notebook, aggregate evidence JSON/figures, and the rebuilt Adoption Toolkit printable files.
- No new dependency; no schema change; no live-money flag change; no analytics registration; no infrastructure; no spend.

## 6. Owner decisions required to leave the Phase 5A gate

**Review decisions (this gate):**

1. Read and approve (or amend) the eight draft artifacts in §1, especially the **final write-up**, **judge README**, **video storyboard** and **public-release checklist**.
2. Confirm the claims discipline in `reports/phase-5a-rubric-review.md` §6 — in particular that no fundraising/adoption lift is claimed and that the Austin comparator is always labelled non-Malaysian.
3. Confirm whether `reports/phase-5a-judge-readme.md` should replace the root `README.md` at public release.

**Blocking owner actions before any submission (none done in Phase 5A):**

4. Save the official Kaggle pages from a signed-in session (pages 1–5 minimum; 6–8 if present) to `research/competition-official/` and run `scripts/36_verify_competition_archive.py` until **ARCHIVE COMPLETE**.
5. From the saved pages, resolve **R1** (one submission vs any daily limit), **R16** (winner agreement / licence compatibility with MIT + CC BY 4.0), **R13** (deadline in owner timezone), **R15** (exact rubric wording), **R17** (eligibility) and **R5** (whether a hosted URL is mandatory). Record the answers in `research/phase-5a-competition-requirements.md`.
6. Run `notebooks/phase_5a_competition_notebook.ipynb` on Kaggle (private Austin dataset, internet off, CPU, Restart & Run All); confirm the expected metrics; save a version; record it.
7. Record the video from `reports/phase-5a-video-storyboard.md` against the live demo; add captions; upload Unlisted; review.
8. Fill the link placeholders in the write-up and judge README; recount the write-up; paste the single Writeup into Kaggle.
9. Complete `reports/phase-5a-public-release-checklist.md` sections A–F; then make the repository public, attach artifacts, submit **once**, and record the submission timestamp.
10. Keep the live simulation demo up throughout judging; do not enable live fundraising.

## 7. Explicitly not done

- No repository visibility change (still private).
- No Kaggle submission, draft, or notebook upload.
- No new expense, account, site registration or infrastructure.
- No production code change; no redesign; no new research or economic modelling.
- No live fundraising, real payments or official tax receipts (all remain locked).
- No claim that the rubric review is an official score; rating is the judges' decision.

## 8. Bottom line

Phase 5A is complete and **stopped at the owner review gate**. The strongest story to tell is the combination of a working, independently tested, simulation-only product with a genuinely honest AI boundary and a reproducible notebook — backed by a research record that includes a negative result which changed the design. The weakest points are the unverified official requirements, the absence of measured real fundraising, and the Austin-to-Malaysia transport gap; all three are disclosed in the drafts and all three have owner actions attached. **Nothing proceeds past this gate until the owner reviews these artifacts and completes the blocking actions in §6.**
