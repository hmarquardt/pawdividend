# Phase 6F — ordered release and submission checklist

> **Phase 6G status (2026-12-19):** steps 0-3 were executed with a new public release dataset and notebook (`pawdividend-care-runway-data-release`, `pawdividend-competition-notebook-release` v1 COMPLETE); the GitHub repository is public. YouTube upload completed 2026-12-19 (https://youtu.be/YerEHjC2dlo) and its URL was added to README, judge README and the write-up. Remaining: Kaggle Writeup creation and submission (see `reports/phase-6g-final-submission-package.md`).

**Status:** prepared for owner authorisation. **Nothing in this checklist has been executed: the repository, Kaggle dataset and notebook are PRIVATE, the film is not uploaded, and the competition entry is not submitted.** Work through it in order; tick a box only when verified, recording the date.

**Deadline:** 2027-02-28, 23:59 UTC (official Kaggle Timeline page; `research/phase-6f-official-requirements-reconciliation.md`).
**Release identity (to record):** GitHub `hmarquardt/pawdividend` · live demo https://pawdividend.elasticbanana.com/ · Kaggle dataset `hmarquardt/pawdividend-care-runway-data-release` snapshot **v1.1.0** · Kaggle notebook `hmarquardt/pawdividend-competition-notebook-release` **version 2 COMPLETE** · film **2:55.10** approved · deployed application revision **`06cb9ab6`** (feature-frozen; not redeployed).

## 0. Pre-release gate — verify before anything becomes public

Run from `~/aifurgood`:

```bash
.venv/bin/python -m pytest -q                                   # expect all tests pass
.venv/bin/python scripts/31_verify_release_candidate.py         # release verifier: errors []
.venv/bin/python scripts/32_git_history_audit.py                # git audit: findings 0
.venv/bin/python scripts/44_verify_deployed_revision.py         # 6/6; deployed 06cb9ab6 unchanged
.venv/bin/python scripts/69_phase6f_sanitization_audit.py       # 6/6 dataset privacy checks
curl -sS https://pawdividend.elasticbanana.com/api/health | python3 -m json.tool   # live_fundraising_enabled: false, mode sandbox_simulated_only
curl -sS https://pawdividend.elasticbanana.com/version.json                         # commit 06cb9ab6...
git status --short                                              # clean tree
git fetch origin && git rev-parse HEAD && git ls-remote origin refs/heads/main       # local == remote
gh repo view hmarquardt/pawdividend --json isPrivate,visibility                # PRIVATE
```

- [ ] All commands above pass as recorded in `reports/phase-6f-final-repository-release-audit.md` (re-run if anything changed).
- [ ] Repository contents reviewed: no `data/`, `artifacts/private/`, `build/`, `dist/`, `.env`, credentials or local absolute paths tracked (`git ls-files | grep -E '^(data|build|dist)/'` empty).
- [ ] Root `README.md` is the judge-facing README; developer README preserved as `DEVELOPER_README.md`; `LICENSE` (MIT), `LICENSE-DOCS` (CC BY 4.0), `THIRD_PARTY_NOTICES.md` present.
- [ ] Owner has reviewed `reports/phase-6f-official-requirements-reconciliation.md`, `reports/phase-6f-dataset-privacy-audit.md`, `reports/phase-6f-youtube-upload-package.md` and the final write-up.
- [ ] No new expenses committed; no application/model/deployment change is part of this release.

## 1. GitHub — make the repository public

1. Sanity checks (above) are green and the tree is clean and pushed.
2. Owner action — GitHub → repository `hmarquardt/pawdividend` → **Settings → General → Danger zone → Change repository visibility → Make public**, OR:

```bash
gh repo edit hmarquardt/pawdividend --visibility public --accept-visibility-change-consequences
```

- [ ] Repository visibility is **public**; confirm `gh repo view hmarquardt/pawdividend --json isPrivate` → `false`.
- [ ] Open https://github.com/hmarquardt/pawdividend in an incognito window: README renders; LICENSE / LICENSE-DOCS render; links resolve (write-up, notebook path, sync guide, dataset provenance, model card, Adoption Toolkit, privacy audit).
- [ ] Confirm GitHub does **not** show a secret-scanning alert (`gh api repos/hmarquardt/pawdividend/secret-scanning/alerts | head`).
- [ ] Confirm `data/`, `artifacts/private/`, build artefacts and restricted records are absent from the public tree.

## 2. Kaggle dataset — make snapshot v1.1.0 public

1. Confirm the uploaded version is the sanitised snapshot and status is ready:

```bash
.venv/bin/kaggle datasets status hmarquardt/pawdividend-care-runway-data-release      # -> ready
.venv/bin/kaggle datasets files hmarquardt/pawdividend-care-runway-data-release | head # SOURCE_CHECKSUMS.json, DATASET_README.md, sanitised CSVs
```

2. Owner action — Kaggle dataset page https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release → **Settings → Sharing / Visibility → Public** (the CLI has no visibility toggle; do not delete versions).

- [ ] Dataset visibility is **Public**; licence field `other` with per-file licences/attribution in `DATASET_README.md` and `SOURCE_CHECKSUMS.json` visible without login.
- [ ] Confirm the file list shows the sanitised column subsets (no `name`, `found_location`, `crossing`, `latitude`, `longitude`, `sourcezipcode`) and that `SOURCE_CHECKSUMS.json` SHA-256 values match the notebook's embedded map (16/16 verified on Kaggle in version 2).

## 3. Kaggle notebook — make version 2 public (keep it private until now)

1. Confirm version 2 is the executed version and latest:

```bash
.venv/bin/kaggle kernels status hmarquardt/pawdividend-competition-notebook-release    # COMPLETE
.venv/bin/python -c "import json; d=json.load(open('artifacts/public/phase6d_kaggle_execution.json')); print(d['executed_version_identifier'], d['execution_status'], d['checks_passed'], '/', d['checks_total'])"   # 2 COMPLETE 12 / 12
```

2. Owner action — Kaggle notebook page https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release → **Settings → Sharing / Visibility → Public** (recommended: change visibility in the UI so the executed version 2 outputs are preserved; the CLI `push --no-run` would create a new unexecuted version).

- [ ] Notebook visibility is **Public**; **version 2** shows as the latest/executed version with outputs (8 figures, tables) and metadata `is_private: false`, CPU, internet off.
- [ ] Open the notebook URL in an incognito window: it renders, the dataset source `hmarquardt/pawdividend-care-runway-data-release` is attached, and “Run all” would work for a logged-in reader (CPU, internet off; ~1 minute).
- [ ] Do **not** attach the PetFinder.my competition source; the notebook runs with the labelled previously computed aggregate counts.

## 4. YouTube — upload the approved film

Follow `reports/phase-6f-youtube-upload-package.md` (title, description, tags, thumbnail, captions SRT, **AI/altered-content disclosure = Yes**, “not made for kids”, chapters starting 0:00).

- [ ] Upload `~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` (2:55.10).
- [ ] Thumbnail `reports/phase-6f-youtube/thumbnail-1280x720.jpg`; subtitles `~/pawdividend-video/out/captions.srt` (English, with timing).
- [ ] Visibility **Unlisted** during review; set **Public** before submission (do not leave Private).
- [ ] Play back in an incognito window to the end; captions legible; audio audible; chapters appear.
- [ ] Record the URL and fill the video placeholder in `reports/phase-5a-final-writeup.md` (“Video (2:55): …”) and `README.md` (judge README line “Demo video (2:55, ≤ 3 minutes)”); commit and push to `main`.

## 5. Competition write-up — create the single Kaggle Writeup

1. Open https://www.kaggle.com/competitions/petfinder-ai-fur-good → **Writeups → New Writeup**.
2. Paste the body of `reports/phase-5a-final-writeup.md` (heading → “Try it” section). Do not paste the italic revision note or tick-box instructions; keep the text under **1,500 words** (count it again in the editor; `wc -w` = 1,468).
3. Verify the four links resolve in an incognito window (live demo; GitHub repository; Kaggle notebook; YouTube video) and confirm the write-up contains none of: API keys, passwords, private credentials.
4. **Project Files:** attach the public notebook `hmarquardt/pawdividend-competition-notebook-release` (version 2).
5. **Project Link:** live demo https://pawdividend.elasticbanana.com/ and GitHub https://github.com/hmarquardt/pawdividend.
6. **Media Gallery:** add the YouTube video URL (≤ 3 min), cover image `reports/phase-6f-youtube/thumbnail-1280x720.jpg`, and the recommended product screenshots from `artifacts/public/phase6c_production_screenshots/`:
   `1280-planner-complete.png`, `1280-planner-abstain.png`, `1280-manual-budget.png`, `1280-portrait-intake.png`, `1280-target-accepted-edited.png`, `1280-operator-approved.png`, `1280-sponsor-backed-receipt.png`, `1280-operator-reconcile.png`.
7. Confirm the **Project Writeup** answers all four official prompts: who pays and how money reaches PetFinder.my/shelters/rescuers; which payment/sponsor hooks are simulated; how the model was validated in the notebook; monthly hosting + inference cost per 1,000 active users versus expected funds raised.
8. Save the draft, then re-check links and the word count once more.

- [ ] Draft saved and re-read; word count ≤ 1,500; all links live.
- [ ] Notebook attached under Project Files; live demo + GitHub links present; Media Gallery has video, cover image and screenshots.

## 6. Submit (single entry, before deadline)

- [ ] Owner has explicitly authorised submission.
- [ ] Press **Submit** on the Kaggle Writeup **before 2027-02-28 23:59 UTC** (rules: one submission per team; unsubmitted drafts are not judged).
- [ ] Confirm the submission appears as submitted/entered on the competition Writeups page and the notebook, dataset, live URL and video remain online through judging.
- [ ] Keep the repository, dataset and notebook **public** until judging concludes (anticipated winners announcement 2027-04-30).

## 7. After submission — monitoring and rollback notes

- Do not edit application code or redeploy: the deployed revision `06cb9ab6` and its evidence (`artifacts/public/phase6c_production_screenshots/`, acceptance reports) are what the write-up references.
- If the live demo is unavailable, restore the existing Cloudflare deployment per `doc/cloudflare-release-runbook.md`; if the lab environment changed the demo behaves as recorded only on `06cb9ab6`.
- If a link breaks, fix the write-up (editable until the deadline — resubmit after editing) or restore the resource; do not add claims that are not in `reports/phase-5a-rubric-review.md`.
- **Rollback for visibility errors:** set the repository/dataset/notebook back to private only if the owner chooses to withdraw (the submission would then violate the eligibility requirement for a public notebook — treat the visibility change as the release decision).
- Keep the film in `~/pawdividend-video` and the YouTube video unlisted only if the owner deliberately chooses that; public is recommended so judges can watch it in the Media Gallery.
