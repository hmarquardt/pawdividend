# Phase 6F — findings: final competition release preparation

> **Phase 6G addendum (2026-12-19):** the authorised public release was executed. The GitHub repository is public; a fresh public Kaggle release dataset (`hmarquardt/pawdividend-care-runway-data-release`, snapshot v1.1.0) and a clean public release notebook (`hmarquardt/pawdividend-competition-notebook-release`, version 1 COMPLETE) are public; the original private dataset and notebook remain private and untouched. See `reports/phase-6g-public-release.md`.

**Phase 6F commit:** `c4eb06fb036d700bc2d51a6a23e8f9f8a7f154ea` (content) · **Date:** 2026-12-18 · **Status: STOPPED BEFORE owner authorisation for visibility changes, video upload or competition submission.** The repository, Kaggle dataset and Kaggle notebook remain **private**; the film is approved but not uploaded; the competition entry is not submitted; the deployed application and model are unchanged (`06cb9ab6`, `sandbox_simulated_only`).

**Hard constraints honoured:** no application changes; no model training changes; no deployment; no repository/dataset/notebook visibility change; no YouTube upload; no Kaggle submission; no new expenses; every dataset/model redistribution boundary preserved.

## 1. Official competition requirements reconciled with authenticated Kaggle access

The official pages were saved through the authenticated Kaggle API on **2026-12-18T23:17:41Z**: `research/competition-official/kaggle-competition-pages-2026-12-18.json` (competition `petfinder-ai-fur-good`; pages: `Description`, `Timeline`, `Submission Requirements`, `data-description`, `Evaluation`, `rules`, `abstract`, `tracks-and-awards`, `judges`). `scripts/36_verify_competition_archive.py` now reads this snapshot → **ARCHIVE COMPLETE** (previously `ARCHIVE INCOMPLETE` because the pages needed signed-in access). Full reconciliation: **`research/phase-6f-official-requirements-reconciliation.md`**.

**Confirmed facts (official):** start 2026-12-15; **final submission deadline 2027-02-28, 23:59 UTC**; winners ~2027-04-30. One Kaggle Writeup per team **≤ 1,500 words** (editable; unsubmitted drafts are not judged); attached **private notebooks/datasets become public automatically after the deadline**. Required attachments: **Media Gallery** (cover image, product screenshots, **YouTube walkthrough ≤ 3 minutes**); **public Kaggle Notebook** under Project Files that runs end to end; **public project link** (live system + public GitHub repo if code lives outside the notebook); write-up must cover who pays / how money reaches the rescuer, which payment/sponsor hooks are simulated, how the model was validated, and **monthly hosting + inference cost per 1,000 active users vs expected funds raised**. No credentials in write-up or notebook. Eligibility: working system on fresh inputs; notebook with real ML ("websites or apps with no data science or machine learning behind them are not eligible"); purely digital fundraising; no scraping PetFinder.my. Rubric: **Data Science & Modeling 30% · Impact & Viability 30% · Functionality & UX 20% · Operating Cost & Margin 10% · Write-up & Demo Video 10%**; **reviewers screen on the demo video first to shortlist the Top 100**. Winner licence: OSI-approved (MIT/Apache 2.0) code + CC BY 4.0 documentation — **compatible with our MIT + CC BY 4.0 licences**. Data access: competition use and non-commercial/academic research. Prizes: $50,000 total (Main Track $35,000; three $5,000 category awards).

**PawDividend position:** live demo, notebook, dataset, write-up (1,468 words, `wc -w`), film (2:55.10 ≤ 3:00) and licences all satisfy the stated requirements. Only the owner-authorised visibility changes, YouTube upload and submission remain.

## 2. Kaggle dataset privacy audit and sanitisation

Audit of snapshot **v1.0.0** found unnecessary personal information in the raw shelter CSVs (not used by any model):
- Austin: pet names (`name`), free-text **found-location/address text** (`found_location`), plus unused fields;
- Long Beach: pet names (`animal_name`), **street-address text** (`crossing`), **exact GPS coordinates** (`latitude`, `longitude`, `geopoint`), `jurisdiction`;
- Louisville: **ZIP/postal codes** (`sourcezipcode`, `jurisdiction`), `kennel`, record `ObjectId`, free-text and administrative fields.

**Sanitisation (necessary, completed):** `scripts/64_phase6d_build_dataset.py` now writes each raw CSV as a **column subset** containing only the fields required to reproduce the harmonised episodes; row counts unchanged (173,812 / 173,775 / 58,582 / 65,585). Snapshot **v1.1.0: 16 files, 47.7 MB (was 98.0 MB)**; harmonised parquet (249,262 rows), model artifact and aggregate JSONs byte-identical. `scripts/53_phase6a1_harmonize_shelters.py` gained one tolerance line for the omitted `name` column. Per-file `columns_kept`, `columns_removed` and original source checksums are recorded in `artifacts/public/phase6d_dataset_manifest.json`.

**Redistribution rights / attribution confirmed:** Austin = public domain (data.austintexas.gov); Long Beach = **CC BY 4.0** (attribution “City of Long Beach Animal Care Services (data.longbeach.gov) — CC BY 4.0” present in `DATASET_README.md` and provenance); Louisville = **PDDL 1.0**; Karlan & List = **CC0 1.0** (retained unchanged — donor-level covariates, **no direct identifiers**, scan empty); PawDividend artifacts = MIT/CC BY 4.0. Excluded: Sonoma and Dallas raw records (no explicit redistribution licence — external evaluation aggregates only) and all PetFinder.my competition records/images/weights.

**Audit verification (`scripts/69_phase6f_sanitization_audit.py --reharmonize`) — 6/6:** no forbidden columns; required columns present; row counts unchanged; Karlan–List no direct identifiers; no row-level keys in 9 aggregate JSONs; **re-harmonisation from the sanitised CSVs reproduces the snapshot parquet exactly** (249,262 rows identical). Snapshot retrain verification: max metric difference **0.0**. Details: **`reports/phase-6f-dataset-privacy-audit.md`**.

**Kaggle re-verification:**
- Dataset v1.1.0 uploaded as a new private version (`kaggle datasets version`, status `ready`; file listing shows the sanitised column subsets).
- Notebook rebuilt (`scripts/63_build_phase6d_notebook.py`) with the new 16-file SHA-256 map; local clean-kernel run **8/8** checks, `snapshot verified: 16 files | 47.7 MB`, metrics unchanged.
- **Kaggle execution: notebook version 2, status COMPLETE** (private, CPU, internet off, accelerator none, kernel id_no `153167504`): **60.9 s** wall-clock, **694.9 MB** peak RSS, training 10.3 s, **8 figures**, **0 errors**, 16/16 checksums verified. Reproduced: adoption Brier 84 d **0.1735**, AUROC **0.8154**, duration MAE **16.8867 d**; max discrepancy vs recorded Phase 6B **0.0**; retrained compact model vs deployed Phase 6C artifact **0.0**; pure-Python vs LightGBM **2.67e-08**; planner **5/5**; missingness rule **1.0**; order invariant **True**. Kaggle environment: Python 3.13.18, numpy 2.1.3, pandas 2.3.3, scikit-learn 1.6.1, LightGBM 4.6.0, matplotlib 3.10.0 — no compatibility changes needed. **12/12 evidence checks** (`artifacts/public/phase6d_kaggle_execution.json`, log `artifacts/public/phase6d_kaggle_execution_log.txt`).

**Verification note:** the recorder's zero-cell-error check was refined to count non-warning error lines in stderr (the Kaggle stderr contains one benign nbformat `MissingIDFieldWarning` that mentions the phrase “hard error in future nbformat versions”; there are no error outputs or tracebacks).

## 3. Final repository release audit

**`reports/phase-6f-final-repository-release-audit.md`** — no release-blocking defect:

| Check | Result |
|---|---|
| Repository visibility | **PRIVATE** (unchanged) |
| Release verifier (`scripts/31`) | passed — 54 runtime files, 115 files leak-scanned, 206 needles, errors [] |
| Git history audit (`scripts/32`) | passed — 545 tracked/stageable files, findings [] |
| Deployed revision (`scripts/44`) | 6/6 — `06cb9ab6` unchanged; docs/evidence-only commits after it |
| Test suite | **159 passed** |
| Tracked sensitive paths | none (`data/`, `build/`, `dist/`, `.venv/`, `artifacts/private/` ignored; only `.env.example` tracked) |
| Licences | MIT code + CC BY 4.0 docs + `THIRD_PARTY_NOTICES.md` |
| Competition archive | **ARCHIVE COMPLETE** |
| Dataset privacy audit | **6/6** |

## 4. Judge-facing README installed as the root README

- Root **`README.md`** is now the judge-facing README (Phase 6F revision): 60-second tour, what is real/simulated/AI, evidence table (updated to snapshot **v1.1.0**, notebook **version 2 COMPLETE**, 60.9 s, 695 MB RSS), adoption/licence section, claims discipline.
- The prior developer/operator README is preserved as **`DEVELOPER_README.md`** (with a pointer to the root README), keeping every relative link working.
- Links in the README: live demo (public), GitHub repository, Kaggle notebook, Kaggle dataset, write-up file, privacy audit, official requirements reconciliation; the **video URL remains a placeholder** until the film is uploaded.

## 5. YouTube upload package

**`reports/phase-6f-youtube-upload-package.md`** + thumbnail `reports/phase-6f-youtube/thumbnail-1280x720.jpg` (from the film’s own opening title card): recommended title and alternatives, complete description with chapters, tags, step-by-step Studio instructions (thumbnail, SRT captions, “not made for kids”, **AI/altered-content disclosure = Yes** with exact text), visibility guidance (Unlisted → Public at submission), Media Gallery screenshot list. No upload performed.

## 6. Competition write-up finalised (≤ 1,500 words)

**`reports/phase-5a-final-writeup.md`** — final Phase 6F revision, **1,468 words** (`wc -w`; 1,459 after stripping markdown punctuation — under the 1,500 limit). Includes: the humanitarian problem; who pays and how money reaches the rescuer; which hooks are simulated; validation and negative results; the Care Runway Planner design, thresholds, abstention and operator control; **operating cost per 1,000 active users** (≈ $1.26/month hosting; ~0.04 ms advisory and ~2.4 ms planner inference; ≈ $137/month standalone or $85 integrated including support vs illustrative $18 allowance — estimates); Kaggle execution evidence; licences and data exclusions; explicit limits (no measured donation/adoption/welfare uplift, no Malaysian validation, Dallas calibration failure); and links: live demo, GitHub, Kaggle notebook, Kaggle dataset — only the video URL remains a placeholder.

## 7. Ordered release and submission checklist

**`reports/phase-6f-release-and-submission-checklist.md`** — ordered gates: 0) pre-release verification → 1) GitHub public → 2) Kaggle dataset public → 3) Kaggle notebook public → 4) YouTube upload → 5) Kaggle Writeup creation with attachments → 6) submit before the deadline → 7) monitoring/rollback. Exact commands and URLs are included; **nothing in it is executed in Phase 6F**.

## 8. Production application verification

Verified live on 2026-12-18 at https://pawdividend.elasticbanana.com/: `GET /api/health` → `{"status": "ok", "mode": "sandbox_simulated_only", "live_fundraising_enabled": false}`; `GET /version.json` → commit **`06cb9ab6c484a8d4030ed6ca9aebc3491c77f227`**, `mode: sandbox_simulated_only`; homepage HTTP **200**. Application, model and deployment unchanged.

## 9. Files added/changed

| Kind | Path |
|---|---|
| Official pages + archive | `research/competition-official/kaggle-competition-pages-2026-12-18.json`, `archive_manifest.json`, `README.md`; `scripts/36_verify_competition_archive.py` |
| Requirements reconciliation | `research/phase-6f-official-requirements-reconciliation.md` |
| Dataset privacy audit | `reports/phase-6f-dataset-privacy-audit.md`, `artifacts/public/phase6f_dataset_pii_audit.json`, `scripts/69_phase6f_sanitization_audit.py` |
| Dataset rebuild tooling | `scripts/64_phase6d_build_dataset.py` (sanitised columns, v1.1.0), `scripts/53_phase6a1_harmonize_shelters.py` (name-column tolerance), `scripts/67_render_dataset_provenance.py` |
| Notebook + evidence | rebuilt `notebooks/pawdividend_competition_notebook.ipynb`, `artifacts/public/phase6d_{dataset_manifest,notebook_build,notebook_execution,kaggle_execution}.json`, `phase6d_kaggle_execution_log.txt`, `research/phase6d-dataset-provenance.md` |
| Sync/verification scripts | `scripts/63_build_phase6d_notebook.py`, `65_kaggle_sync.py`, `66_validate_phase6d_notebook.py`, `68_record_kaggle_execution.py` |
| Root README + archive | `README.md` (judge-facing), `DEVELOPER_README.md` |
| YouTube package | `reports/phase-6f-youtube-upload-package.md`, `reports/phase-6f-youtube/thumbnail-1280x720.jpg` |
| Write-up, checklist, audit | `reports/phase-5a-final-writeup.md`, `reports/phase-5a-judge-readme.md`, `reports/phase-6f-release-and-submission-checklist.md`, `reports/phase-6f-final-repository-release-audit.md` |
| Docs refreshed | `doc/kaggle-sync-and-reproducibility-guide.md`, `doc/notebook-verification-procedure.md`, `doc/care-runway-model-card.md`, `reports/phase-6d-findings.md` (Phase 6F addendum) |
| Tests updated | `tests/test_phase6d_release.py` (v1.1.0, version 2, sanitisation assertions), `tests/test_phase2d_readiness.py` (archive complete via authenticated snapshot) |

## 10. Residual limitations and open items

- **Kaggle notebook/dataset and repository remain private** until the owner authorises the visibility changes (checklist §1–§3). The official Submission Requirements note says a private notebook/dataset attached to a Writeup becomes public after the deadline; the recommendation is to publish both at submission so judges can run immediately.
- **Video URL placeholder** in the write-up and README until the YouTube upload is done; the upload package is ready.
- **No Malaysian validation** and **no measured donation/adoption/welfare uplift** are claimed anywhere; the Care Runway Planner remains a US multi-shelter planning prior with documented Dallas base-rate failure.
- 1,468-word write-up has limited remaining headroom (32 words) if the owner adds text at submission.
- Dataset v1.1.0 has been uploaded to Kaggle but is private; only the sanitised columns are in it; re-harmonisation from it reproduces the exact parquet.
- The archived official pages are the Kaggle API text snapshot (not a browser print); the archive verifier accepts this source and records its SHA-256.

## 11. Gate

**Stopped for owner authorisation** before: changing repository, dataset or notebook visibility; publishing the video; submitting the competition entry. Nothing in Phase 6F changed the deployed application, the model or any financial safeguard.
