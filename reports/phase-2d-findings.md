# PawDividend Phase 2D findings — product acceptance, demonstration and submission readiness

**December 17, 2026 · implementation and readiness phase (not an audit).** Scope: judge the working product from four perspectives, close the presentation gaps that would block adoption, prepare (not perform) the private push, hosting, demonstration and submission. Nothing was pushed, deployed, spent, submitted or connected to live fundraising.

## 1. Results at a glance

| Check | Result |
|---|---|
| Repository test suite (`python -m pytest -q`) | **101 passed** in 51.84 s (93 Phase 2C + 8 new `tests/test_phase2d_readiness.py`) |
| Phase 2B-R adversarial harness (`scripts/24_phase2br_independent_review.py`) | **63 / 63** on the Phase 2D code |
| Independent browser harness (`scripts/25_phase2br_independent_browser.py`) | **17 / 17**, zero console/page errors |
| Elastic Banana web-standard validator (`check-build --browser`) | **0 errors, 0 warnings** |
| Release candidate verifier (`scripts/31_verify_release_candidate.py`) | **passed** — 49 runtime files hash-verified, 72 files scanned, 206 restricted identifiers sampled, 0 leaks |
| Git history audit (`scripts/32_git_history_audit.py`) | **passed**, 0 findings, 308 tracked/stageable files, no remote configured |
| Product journey review (`scripts/35_product_journey_review.py`) | 19 recorded steps across 4 personas + mobile, **17 screenshots**, one expected HTTP 400 (deliberate blocked approval) |
| Competition archive (`scripts/36_verify_competition_archive.py`) | `ARCHIVE INCOMPLETE` — official Kaggle pages not retrievable without a signed-in browser (expected) |
| Phase 2D push manifest (`scripts/37_build_private_push_manifest.py`) | 307 files, 8,921,928 bytes, **`push_authorized: false`** |
| Write-up draft | **1,179 words** (limit 1,500 per secondary sources) |

Evidence refreshed in this phase: `artifacts/public/phase2br_independent_api_evidence.json` (63/63, 17:24 UTC), `artifacts/public/phase2br_independent_browser_evidence.json` (17/17, 17:19 UTC), `artifacts/public/phase2d_journey_review/journey_observations.json` + `screenshots/`, `artifacts/public/phase2d_private_push_manifest.json`, `artifacts/public/phase2c_runtime_release_manifest.json` (rebuilt after the UI edits), `research/competition-official/archive_manifest.json`.

## 2. Workstream 1 — Competition requirements

- Official pages were **not retrievable**: `/overview`, `/data`, `/rules`, `/evaluation`, `/overview/submission-requirements` and an arbitrary discussion URL all returned the same 5,963–6,013-byte JavaScript shell; `petfinder.my/AIFurGood` returned HTTP 403. Nothing was scraped from PetFinder.my.
- Archive protocol and attempt log: `research/competition-official/README.md`. Two third-party summaries were saved with explicit labels: `secondary-2026-12-17-tavondo.md` and `secondary-2026-12-17-aicontest.md`.
- `research/phase-2d-competition-requirements.md` splits 18 requirement rows into **verified (primary) / owner-confirmed / secondary / assumed**. Verified-primary is currently empty; the owner's earlier confirmation (simulated payments permitted; one submission per team) and the secondary sources agree on every deliverable we prepare. The one conflict — one submission per team vs "up to 5 a day" (Tavondo) — and the winner agreement stay open until the Rules page is saved.
- `scripts/36_verify_competition_archive.py` hashes the five expected `official-*.html` files, checks required phrases and writes `archive_manifest.json`; it exits non-zero until the owner saves them.

## 3. Workstream 2 — Product acceptance review

- `scripts/35_product_journey_review.py` starts the app on a temporary database and drives Chromium through **shelter administrator, matching sponsor, prospective donor and competition judge** journeys plus a 412×915 mobile spot-check.
- Seven findings were fixed, all presentation only: `[hidden]` CSS defect that showed "Open a sandbox session" permanently; the **advisory comparator was invisible in the UI** and is now shown after profile creation beside the documented-care signal with an explicit "research comparison only" sentence; campaign-strip ordering and plain wording; intake label vocabulary; a dead-end Approve button for unverified organisations; research-tab jargon and scenario numbering; donor-card placeholders.
- Deliberately unchanged: seed data, welfare rules, ledger, reconciliation, admission limits, advisory artifact, API contracts; no new routes or tabs.
- Full findings, per-persona tables and residual friction: `reports/phase-2d-product-acceptance.md`. Demonstration scenario data: `reports/phase-2d-demo-plan.md`.

## 4. Workstream 3 — Repository and release preparation

- `LICENSE` and `LICENSE-DOCS` now name **Hank Marquardt** as copyright holder with **Elastic Banana** as publishing identity; every exclusion (competition data, restricted weights, third-party datasets, internal material) is preserved.
- `doc/provenance-confirmation-checklist.md` restates the seven confirmations as tick-box items with consequences; `doc/contributor-provenance.md` records the proposal as unconfirmed.
- `doc/private-push-runbook.md` gives the exact preconditions and commands for a **private** first push; no remote exists (`git remote -v` empty). `scripts/37_build_private_push_manifest.py` refuses `push_authorized: true` unless called with `--owner-approved`.
- `scripts/32_git_history_audit.py` passes over 308 tracked/stageable files with 0 findings.

## 5. Workstream 4 — Hosting

- `doc/hosting-recommendation.md`: **Fly.io**, one `shared-cpu-1x` 512 MB machine in Singapore, built from the repository `Dockerfile`, configured by `fly.toml`, no volume and no database service; TLS and certificate from the Fly proxy; **≈ US$3–5/month**, teardown `fly apps destroy pawdividend` plus DNS removal. Alternatives costed (Hetzner ≈ €4.30, local-only fallback). Analytics deferred.
- Added `Dockerfile` (pinned `requirements-serving.txt`, non-root user, health check, secure-cookie and forwarded-for env, no secrets), `.dockerignore` and `fly.toml`. No image was built or pushed and no account was created.

## 6. Workstream 5 — Research and AI claims

- `research/phase-2d-ai-claims-for-judges.md` explains, for judges: what rules decide and what the model only advises, the comparator's metrics and baselines (AUROC 0.7372/0.7372, Brier 0.2042/0.2050, p50 0.038 ms), five stated limitations, and the one-sentence summary.
- **SCI-01 resolved by narrowing claims** (no expanded research): the restricted PetFinder.my files are absent, so the isolation rerun cannot be executed. The strict-isolation claim is withdrawn; no active document asserts it; the write-up states the limitation; the register records the decision.

## 7. Workstream 6 — Adoption Toolkit

- Added `doc/adoption-toolkit/00-deployment-quickstart.md` (local run, settings table, container, pre-launch checks, operating routine, support boundary) and linked it first in the toolkit README. Printable HTML and PDF rebuilt (`scripts/34_build_adoption_toolkit_printable.py`). No separate application or consulting package.

## 8. Workstream 7 — Demonstration and acceptance artifacts

| Artifact | File |
|---|---|
| Hosted demonstration plan | `reports/phase-2d-demo-plan.md` |
| 3-minute video storyboard (2:55) | `reports/phase-2d-demo-storyboard.md` |
| Write-up draft (1,179 words) | `reports/phase-2d-writeup-draft.md` |
| Notebook restart-and-run procedure | `doc/notebook-verification-procedure.md` |
| Pixel 9a + desktop acceptance checklist | `doc/physical-device-acceptance-checklist.md` (updated) |
| Decision brief | `reports/phase-2d-decision-brief.md` |
| Owner action list | `reports/phase-2d-owner-checklist.md` |

## 9. Gates after Phase 2D

| Gate | Status |
|---|---|
| G1 tests | **Pass** (101) |
| G2 artifact | **Pass** (verifier `passed: true`) |
| G3 rights | **Blocked — owner** (seven confirmations; proposed holder recorded) |
| G4 web standard | **Pass** (0 errors); CFLab Site registration deferred as instructed |
| G5 hosting | **Prepared, not started** (Dockerfile, fly.toml, costed recommendation; spend not approved) |
| G6 competition | **Blocked** — official pages unsaved; notebook Kaggle run, video and write-up placeholders pending |
| G7 decision | **Pending** — owner brief in `reports/phase-2d-decision-brief.md` |

## 10. Open blockers and owner actions

1. Seven provenance confirmations, private repository creation, private push.
2. Save five official Kaggle pages; resolve R1 (submission limit) and R16 (winner agreement).
3. Approve or decline ≈ US$3–5/month hosting; deploy and add DNS if approved.
4. Run the Pixel 9a + desktop checklist and sign it.
5. Kaggle restart-and-run of the notebook; record the video; fill write-up placeholders; then — as separate approvals — make the repository public and submit.

Ordered checklist: `reports/phase-2d-owner-checklist.md`.

## 11. Completion evidence

| Requested | Delivered |
|---|---|
| Competition requirements archived | Protocol + attempts log + two labelled secondary captures; verified/secondary/assumed matrix; archive verifier script (official pages still owner action) |
| Product acceptance from four perspectives | Journey harness, 17 screenshots, acceptance report, seven targeted UI fixes, demo scenario |
| Private-push preparation | Provenance checklist, runbook, private push manifest (`push_authorized: false`), git audit pass |
| Hosting | Costed recommendation, `Dockerfile`, `fly.toml`, `.dockerignore`, teardown procedure — nothing deployed or spent |
| AI claims and SCI-01 | Judge-facing explanation; claim narrowed and recorded |
| Adoption Toolkit finalised | Deployment quickstart added and linked; printable regenerated |
| Demonstration and acceptance | Hosted plan, storyboard, write-up draft, notebook procedure, Pixel 9a checklist |
