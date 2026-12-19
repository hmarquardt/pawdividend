# Phase 6G — authorised public release of PawDividend

**Date:** 2026-12-19 (UTC) · **Status: public release executed; stopped before the competition submission, pending owner final review after the YouTube URL is available.**

**Authorisation:** owner acceptance of Phase 6F and explicit authorisation to (1) create a fresh Kaggle release dataset with only the sanitised v1.1.0 snapshot and keep the original dataset private; (2) create a clean competition notebook referencing only the new dataset, execute on Kaggle CPU with internet disabled and verify; (3) update docs with final URLs; (4) confirm safety for public distribution; (5) make dataset, notebook and GitHub repository public; (6) verify unauthenticated access and simulation-only status; (7) deliver final YouTube package + copy-ready write-up; (8) commit evidence and record final public URLs. **The application, trained model and approved film were not changed; the original private research dataset/notebook were not deleted.**

## 1. Final public URLs (recorded)

| Asset | Public URL | Status |
|---|---|---|
| **GitHub repository** | https://github.com/hmarquardt/pawdividend | **PUBLIC** (confirmed via unauthenticated GitHub API: `private: false`, `visibility: public`, branch `main`) |
| **Kaggle release dataset** (snapshot `v1.1.0`) | https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release | **PUBLIC** (unauthenticated Kaggle API: HTTP 200, `isPrivate: false`) |
| **Kaggle release notebook** | https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release | **PUBLIC** — **version 1, status COMPLETE** (CPU, internet off; 13/13 evidence checks) |
| **Live simulation demo** | https://pawdividend.elasticbanana.com/ | Public HTTP 200; `/api/health` → `sandbox_simulated_only`, `live_fundraising_enabled: false`; `/version.json` → commit `06cb9ab6…` |
| **Original private research dataset** | `hmarquardt/pawdividend-care-runway-data` | **PRIVATE** (unchanged; unauthenticated view HTTP 403) |
| **Original private research notebook** | `hmarquardt/pawdividend-competition-notebook` | **PRIVATE** (unchanged; unauthenticated page HTTP 404) |
| YouTube video | https://youtu.be/YerEHjC2dlo | **Uploaded by owner (2026-12-19)** — 2:55.10; URL inserted in README, judge README, write-up and copy-ready write-up |

## 2. What was done, in order

### 2.1 Fresh public release dataset (sanitised v1.1.0 only)

- Rebuilt the v1.1.0 snapshot into a **new staging directory** (`build/kaggle/pawdividend-care-runway-data-release`) with `scripts/64_phase6d_build_dataset.py --out … --dataset-slug pawdividend-care-runway-data-release --dataset-title 'PawDividend care-runway public dataset release'`.
- Verified the rebuild: 16 files, **47.7 MB**, **file SHA-256 identical to the audited v1.1.0 snapshot** (`True`), snapshot retrain verification max metric difference **0.0**.
- Re-ran the privacy audit on the new staging (`scripts/69_phase6f_sanitization_audit.py --stage … --reharmonize`) → **6/6** checks, including re-harmonisation identical (249,262 rows).
- Created the dataset with `kaggle datasets create -p build/kaggle/pawdividend-care-runway-data-release --public --keep-tabular` → **“Your public Dataset is being created”**; `kaggle datasets status …` → `ready`; file list matches the 16 sanitised files. Dataset id `hmarquardt/pawdividend-care-runway-data-release`, title “PawDividend care-runway public dataset release” (first attempt with a 54-char title was rejected — Kaggle limit 50 chars — and corrected).
- The original dataset `hmarquardt/pawdividend-care-runway-data` and its versions were left untouched (private).

### 2.2 Clean competition notebook (release dataset only)

- `scripts/63_build_phase6d_notebook.py --kernel-slug pawdividend-competition-notebook-release --kernel-title "PawDividend competition notebook release" --kernel-stage build/kaggle/pawdividend-competition-notebook-release --public` rebuilt the notebook (36 cells, 8 figures) so that it references **only** `hmarquardt/pawdividend-care-runway-data-release` (old dataset id occurrences in the notebook: **0**; release id occurrences: 5) and embeds the new 16-file SHA-256 map.
- Kernel metadata: `is_private: false`, `enable_gpu: false`, `enable_internet: false`, `dataset_sources: ["hmarquardt/pawdividend-care-runway-data-release"]`.
- **Local clean-kernel execution** (`PAWDIVIDEND_KAGGLE_DATA=…release nbconvert --execute`) → 0 errors, 8 figures, 24.3 s, 609.3 MB RSS, `snapshot verified: 16 files | 47.7 MB`; `scripts/66_validate_phase6d_notebook.py` → **8/8** checks; adoption Brier 84 d 0.1735 / AUROC 0.8154 / duration MAE 16.8867 d.
- **Kaggle CPU execution (internet disabled):** pushed (`kaggle kernels push --timeout 10800`) → **Kernel version 1** → polled `RUNNING` → **COMPLETE** → collected logs/outputs/pulled metadata → recorded via `scripts/68_record_kaggle_execution.py --kernel-slug …release --dataset-slug …release --expect-visibility public --dataset-visibility public --out artifacts/public/phase6g_release_kaggle_execution.json` → **13/13 checks passed**.

**Kaggle release execution metrics (version 1, public, CPU, internet off, accelerator none, kernel id_no `153182305`)**

| Metric | Value |
|---|---|
| Status / executed at | **COMPLETE** · 2026-12-19T00:09:30Z |
| Wall-clock / peak RSS / training | **69.2 s** · **677.2 MB** · 12.5 s |
| Figures / cell errors | **8 figures** / **0 errors** |
| Snapshot checksums | **16/16 verified** (v1.1.0, 47.7 MB) |
| Adoption Brier 84 d / AUROC / duration MAE | **0.1735** / **0.8154** / **16.8867 d** |
| Max discrepancy vs recorded Phase 6B metrics | **0.0** |
| Retrained compact model vs deployed Phase 6C artifact | max abs probability difference **0.0** |
| Pure-Python vs LightGBM | **2.67e-08** |
| Planner decisions retrained vs deployed | **5/5** |
| Training data | 180,371 episodes → 576,667 weekly rows; 500 trees |
| Kaggle environment | Python 3.13.18, numpy 2.1.3, pandas 2.3.3, scikit-learn 1.6.1, LightGBM 4.6.0, matplotlib 3.10.0 |

### 2.3 Documentation updated with final URLs

Updated to the release dataset/notebook URLs and public state: `README.md` (judge-facing root), `reports/phase-5a-judge-readme.md`, `reports/phase-5a-final-writeup.md` (**1,461 words**), `reports/phase-6f-youtube-upload-package.md`, `reports/phase-6f-release-and-submission-checklist.md`, `doc/kaggle-sync-and-reproducibility-guide.md` (§0 status rewritten for the public release), `doc/notebook-verification-procedure.md`, `doc/care-runway-model-card.md`, `research/phase-6f-official-requirements-reconciliation.md`, `research/phase6d-dataset-provenance.md` (regenerated from manifest), `reports/phase-6f-dataset-privacy-audit.md`; Phase 6G addenda added to `reports/phase-6f-findings.md`, `reports/phase-6f-final-repository-release-audit.md`, `reports/phase-6f-release-and-submission-checklist.md`.

### 2.4 Public-distribution confirmation before the visibility change

| Check | Result |
|---|---|
| Release verifier (`scripts/31`) | passed — 54 runtime files, 115 files leak-scanned, 206 needles, errors [] |
| Git history audit (`scripts/32`) | passed — findings [] |
| Test suite | **162 passed** (incl. 3 new Phase 6G tests) |
| Notebook outputs scan | no `/Users/`, `/tmp/`, `KAGGLE_API_TOKEN`, `kaggle.json`, `api_token`, `password`, `OPENAI_API_KEY`, `sk-` |
| Dataset staging audit | **6/6** (no forbidden columns; row counts unchanged; Karlan–List no direct identifiers; no row-level keys in aggregates; re-harmonisation identical) |
| Dataset snapshot identity | file SHA-256 identical to the audited v1.1.0 snapshot |
| Old private assets | unchanged (private; not deleted) |
| Application / model / film | unchanged (no `src/`, `deploy/` or model changes; film untouched) |

### 2.5 Visibility changes

- **GitHub:** `gh repo edit hmarquardt/pawdividend --visibility public --accept-visibility-change-consequences` → `isPrivate: false`, `visibility: PUBLIC`.
- **Kaggle dataset:** created public (`--public`). **Kaggle notebook:** created public (`is_private: false` in kernel metadata) and executed to COMPLETE.

## 3. Unauthenticated verification (no credentials)

| Asset | Verification | Result |
|---|---|---|
| GitHub repository | `https://api.github.com/repos/hmarquardt/pawdividend` | `private: False`, `visibility: public`, `default_branch: main`; raw `README.md` HTTP **200** |
| Kaggle release dataset | `https://www.kaggle.com/api/v1/datasets/view/hmarquardt/pawdividend-care-runway-data-release` | HTTP **200**, `isPrivate: False`, title “PawDividend care-runway public dataset release”, 47,762,065 bytes, licence “Other (specified in description)” |
| Kaggle release notebook | `https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release` | HTTP **200**, `<title>PawDividend competition notebook release | Kaggle</title>` |
| Live application | `GET /`, `/api/health`, `/version.json` | home HTTP **200**; `{"status":"ok","mode":"sandbox_simulated_only","live_fundraising_enabled":false}`; commit `06cb9ab6c484a8d4030ed6ca9aebc3491c77f227`, `sandbox_simulated_only` |
| Private assets stay private | old dataset view / old kernel page (unauth) | HTTP **403** / HTTP **404** |
| Simulation-only | `live_fundraising_enabled: false`; live mode unchanged | confirmed |

## 4. Repository state and evidence

- **Public-release code/doc commit:** `1d3076d75fe96fce7be08913309b79ae165f760d` (pushed before the visibility flip; the repository became public at this commit). This report and the Phase 6G submission package are committed in documentation-only follow-ups.
- **Evidence files:** `artifacts/public/phase6g_release_kaggle_execution.json`, `artifacts/public/phase6g_release_kaggle_execution_log.txt`, `artifacts/public/phase6d_dataset_manifest.json` (release dataset id), `artifacts/public/phase6d_notebook_build.json` (release kernel metadata), `artifacts/public/phase6d_notebook_execution.json` (local release run), `artifacts/public/phase6f_dataset_pii_audit.json` (release staging audit), `research/phase6d-dataset-provenance.md`.
- **Tests:** `tests/test_phase6g_release.py` (release execution record, release dataset/URLs, write-up word count) and updated `tests/test_phase6d_release.py` (release kernel metadata).

## 5. Remaining before competition submission (owner steps)

1. ~~Upload the approved film to YouTube and insert the URL~~ — **done 2026-12-19:** https://youtu.be/YerEHjC2dlo is in `README.md`, `reports/phase-5a-judge-readme.md`, `reports/phase-5a-final-writeup.md` and `reports/phase-6g-writeup-copy-ready.md`.
2. Create the single Kaggle Writeup with the copy-ready text (`reports/phase-6g-writeup-copy-ready.md`), attach the release notebook, live demo, GitHub link, video, cover image and product screenshots.
3. Owner final review, then **Submit** before **2027-02-28 23:59 UTC** (single submission per team).

**Stopped before the competition submission** — no writeup has been created or submitted.
