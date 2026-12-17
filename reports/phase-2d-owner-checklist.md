# Phase 2D — remaining owner actions

Ordered so each step unblocks the next. Nothing here has been done for you except where marked.

## A. Provenance and private repository (blocks any push)

- [ ] **A1.** Answer the seven questions in `doc/provenance-confirmation-checklist.md` (copyright holder Hank Marquardt, Elastic Banana as publisher). Append the dated confirmation line to `doc/contributor-provenance.md`.
- [ ] **A2.** Create the GitHub repository `hmarquardt/pawdividend` as **Private**, empty (no README/licence/gitignore).
- [ ] **A3.** Run `doc/private-push-runbook.md` — this is the first time anything leaves the machine. Keep the repository private.

## B. Competition text (blocks any submission)

- [ ] **B1.** Signed in to Kaggle, save the five official pages to `research/competition-official/` using the exact names in that folder's README, then run `python scripts/36_verify_competition_archive.py` and commit.
- [ ] **B2.** Read the saved Rules page and confirm the two open conflicts in `research/phase-2d-competition-requirements.md`: **R1** (one submission per team vs "5 a day") and **R16** (winner agreement / licence obligations). Record the answer in that file.
- [ ] **B3.** Confirm eligibility, deadline in your timezone and whether a hosted URL is mandatory rather than optional.

## C. Hosting (requires spend approval)

- [ ] **C1.** Approve ≈ **US$3–5/month** for one Fly.io `shared-cpu-1x` 512 MB machine, or decline and choose the local-only fallback.
- [ ] **C2.** If approved: `brew install flyctl`, sign in, and follow the six deployment steps in `doc/hosting-recommendation.md`. Set `PAWDIVIDEND_COMMIT_SHA` to the commit you deployed.
- [ ] **C3.** Add the DNS record for `pawdividend.elasticbanana.com` when `fly certs add` asks.
- [ ] **C4.** Smoke-test: HTTPS loads, `/api/health` is 200, one gift, one sponsor preview, reconciliation PASS. Turn on analytics only if you later register a CFLab Site.

## D. Real-device acceptance

- [ ] **D1.** Run `doc/physical-device-acceptance-checklist.md` on your **Pixel 9a** (Chrome, TalkBack) and the desktop browser (Chrome or Safari).
- [ ] **D2.** Sign the outcome (pass / waive in writing) and attach it to the release record. Any failed A3, B2, C3, D4, E2, F2 or G1–G5 blocks sharing a public URL.

## E. Submission artifacts (after B and C)

- [ ] **E1.** Notebook: follow `doc/notebook-verification-procedure.md` — attach the two Austin CSVs as a **private** Kaggle dataset, Restart & Run All, confirm 0.7372 / 0.2050, save a version. Public only at submission.
- [ ] **E2.** Record the three-minute video from `reports/phase-2d-demo-storyboard.md` against the hosted URL; upload **Unlisted**.
- [ ] **E3.** Fill the two `[TO BE ADDED]` placeholders and the video link in `reports/phase-2d-writeup-draft.md`; recount words (limit 1,500; draft 1,179); paste into the single Kaggle Writeup.
- [ ] **E4.** Make the repository public **only now**, after A1–A3, and confirm the `LICENSE` renders and no restricted data is present (`.gitignore` + `scripts/32_git_history_audit.py`).

## F. Decisions when the moment comes

- [ ] **F1.** Approve the single submission (one attempt if R1 says one per team).
- [ ] **F2.** Confirm the winner-licence position once R16 is known.

## Not asked of you

- No analytics registration, no expansion of the research program, no further economic modelling, no production hardening, no live fundraising or real payments.
