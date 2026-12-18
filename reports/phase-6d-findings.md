# Phase 6D — final competition notebook, Kaggle execution and verified evidence

> **Phase 6F addendum (2026-12-18):** the dataset snapshot was privacy-sanitised to **v1.1.0** (pet names, addresses, coordinates and ZIP codes withheld; re-harmonisation parity verified) and the rebuilt notebook was re-executed on Kaggle as **version 2, status COMPLETE** (60.9 s, 694.9 MB RSS, 8 figures, 0 errors, 16/16 checksums, metrics identical, max discrepancy 0.0). The version 1 / v1.0.0 record below is retained as history; see `reports/phase-6f-dataset-privacy-audit.md` and `reports/phase-6f-findings.md`.

**Date:** 2026-12-18 · **Status: COMPLETED AT THE FINAL COMPETITION EVIDENCE ACCEPTANCE GATE.** Application frozen (no code/config/deploy change); repository private; notebook and dataset kept **private**; no Kaggle competition submission; no public release; no video production resumed; no model changes.

**Verified Kaggle execution:**
- **Private notebook:** https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook · **version `1`** · status **`COMPLETE`** (kernel id_no `153167504`)
- **Private dataset:** https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data · snapshot `v1.0.0` (16 snapshot files + README + checksum manifest)
- **Runtime:** Kaggle CPU, accelerator none, internet disabled, ~**60.1 s** notebook wall-clock, **667.3 MB** peak RSS
- **Result:** 0 errors, **8 figures**, **16/16 checksums verified**, recorded metrics reproduced **exactly** (max discrepancy **0.0**), retrained compact model vs deployed artifact **0.0**, pure-Python vs LightGBM **2.67e-08**, planner decisions agree **5/5**

## 0. Deliverables

| Deliverable | Status | Path |
|---|---|---|
| Final competition notebook | **Delivered & executed on Kaggle** — 36 cells, 8 figures; trains the Care Runway model inside the notebook | `notebooks/pawdividend_competition_notebook.ipynb` |
| Kaggle synchronisation & reproducibility guide | **Delivered** | `doc/kaggle-sync-and-reproducibility-guide.md` |
| Dataset provenance & licensing manifest | **Delivered** | `research/phase6d-dataset-provenance.md` + `artifacts/public/phase6d_dataset_manifest.json` |
| Private Kaggle notebook URL + executed version identifier | **Delivered** — URL above, version `1`, status `COMPLETE` | `artifacts/public/phase6d_kaggle_execution.json` |
| Execution logs and reproduced metrics | **Delivered** — Kaggle log preserved; parsed + validated | `artifacts/public/phase6d_kaggle_execution_log.txt`, `artifacts/public/phase6d_kaggle_execution.json`, `artifacts/public/phase6d_notebook_execution.json` |
| Findings report | **Delivered** | this file |

## 1. GitHub ↔ Kaggle integration investigation (and executed workflow)

**Native two-way GitHub synchronisation (evaluated):** in the Kaggle notebook editor **File → Link to GitHub** (dialog may read *Save to GitHub*) authorises the Kaggle GitHub app and selects the **repository** (`hmarquardt/pawdividend`), **branch** (`main`) and **notebook path** (`notebooks/pawdividend_competition_notebook.ipynb`); after linking, **Save Version / Save & Run All** pushes to that path and a pull/push panel is available. Assessment: convenient for viewing, but saves can overwrite GitHub, conflict semantics are undocumented and outputs may be pushed back — **GitHub remains canonical**, no automatic Kaggle→main sync.

**Official Kaggle CLI (v2.2.5) — used for the definitive run:**
- Auth: `kaggle auth login` OAuth (owner completed; cached outside the repo). Config shows `username: hmarquardt`, `auth_method: OAUTH`. No credential was created, printed or committed by this project.
- Dataset: `datasets create|version -p <dir> --keep-tabular` (metadata `dataset-metadata.json`; uploads skip directories by default → the snapshot is deliberately **flat**; `--keep-tabular` preserves byte-level checksums). Created privately (no `--public`): *“Your private Dataset is being created”*.
- Kernel: `kernels push -p <dir> --timeout 10800` (runs), `status`, `logs`, `output`, `pull -m`; metadata `kernel-metadata.json`: `is_private: true`, `enable_gpu: false`, `enable_internet: false`.
- Limitation: kernel metadata cannot pin a dataset version; the notebook verifies embedded SHA-256 values and fails closed instead.

**Executed sequence (owner-authorised OAuth):** `--check-auth` → authenticated (`hmarquardt`) → `--push-dataset` → private dataset created (18 files listed) → `--push-kernel --timeout 10800` → *Kernel version 1 successfully pushed* → status polled `RUNNING` → `COMPLETE` → `--collect` (Kaggle log, pulled source/metadata) → `--record-url/--record-version/--record-status` → evidence parsed and validated by `scripts/68_record_kaggle_execution.py`.

## 2. Final competition notebook — structure and narrative

`notebooks/pawdividend_competition_notebook.ipynb` — 36 cells (18 markdown, 18 code), 8 figures; deterministic builder `scripts/63_build_phase6d_notebook.py`.

1. **Problem and research hypotheses** — H1–H6 outcomes and evidence classes; product decisions.
2. **PetFinder.my dataset exploration** — aggregate counts only (live only if competition data attached through authorised access; otherwise previously computed aggregate table).
3. **Donor-matching experiment and rejection of personalised targeting** — Karlan & List (2007) arms/response live from CC0 microdata; deterministic-split two-part RFM check vs arm-mean baseline; frozen-holdout Holm p-values from public aggregate evidence.
4. **External shelter data: licences, acquisition and harmonisation** — licence/redistribution table, raw row counts, harmonised episode counts, event definitions, missingness table.
5. **Care Runway release model: training (executed)** — 180,371 episodes → 576,667 weekly rows; 500 trees; feature-importance figure; equal shelter weights; frozen hyperparameters.
6. **Chronological validation and statistical baselines (executed)** — model vs pooled and domain-local Aalen–Johansen baselines; macro/per-shelter/per-species tables; coverage distinction; discrepancy check vs recorded Phase 6B evidence.
7. **External-domain performance, calibration failure, missingness and honest error analysis** — Sonoma/Dallas as clearly labelled previously computed aggregate evidence; missingness shelter-identity screen (accuracy 1.0); fixed-profile sensitivity; forced-missing robustness with figure.
8. **Compact export and numerical parity (executed)** — 336 KB compact trees; pure-Python vs LightGBM parity; retrained vs deployed artifact comparison; pure-Python latency.
9. **Fundraising-target calculation, uncertainty handling, abstention and manual budgeting (executed)** — five representative profiles; complete recommendation; non-material/material partial sensitivity; low-information abstention with manual budget (30 × RM25 = RM750); horizon-limited unreached p90 (null, never day 84); cumulative-incidence figure.
10. **What the model does not decide** — documented-care rules; order invariant to model scores over 100 random permutations.
11. **Limitations, claims discipline and work not done**.
12. **Appendix** — reproducibility contract, dataset table, exclusions, execution record cell.

Primary model training and validation are **executable**; previously computed aggregate evidence is explicitly distinguished; no Malaysian validation or measured-uplift claims.

## 3. Execution evidence — local clean kernel and definitive Kaggle run

**Local clean-kernel execution** (`artifacts/public/phase6d_notebook_execution.json`, 8/8 checks): 0 errors · 8 figures · 20.6 s · 727.3 MB peak RSS; Python 3.12.13, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, LightGBM 4.7.0, matplotlib 3.11.2, seed 42; Brier 0.1735 / AUROC 0.8154 / MAE 16.8867; max metric discrepancy vs Phase 6B 0.0; retrained vs deployed artifact 0.0; pure-Python vs LightGBM 2.67e-08; planner decisions 5/5.

**Definitive Kaggle execution** (`artifacts/public/phase6d_kaggle_execution.json`, 12/12 checks; raw Kaggle log in `artifacts/public/phase6d_kaggle_execution_log.txt`):

| Property | Verified value |
|---|---|
| Kernel / version / status | `hmarquardt/pawdividend-competition-notebook` · version **1** · **COMPLETE** (id_no `153167504`) |
| Privacy / CPU / internet | `is_private: true` · `enable_gpu: false` · `enable_internet: false` · accelerator none |
| Kaggle image | `gcr.io/kaggle-images/python@sha256:7de5e1496c568335455c8bb1f86f5c36f0591e87e92e9aa9f0eefcd07f227c66` |
| Environment | Python **3.13.18** (Linux) · numpy **2.1.3** · pandas **2.3.3** · scikit-learn **1.6.1** · LightGBM **4.6.0** · matplotlib **3.10.0** · seed 42 |
| Snapshot verification | `snapshot verified: 16 files | 98.0 MB` — **16/16 checksums passed on Kaggle** |
| Training | 180,371 episodes → 576,667 weekly rows; 500 trees; **10.1 s** |
| Headline metrics (internal macro) | adoption Brier 84 d **0.1735** · AUROC 84 d **0.8154** · duration MAE **16.8867 d** |
| Max absolute discrepancy vs recorded Phase 6B metrics | **0.0** |
| Retrained compact model vs deployed Phase 6C artifact | max abs probability difference **0.0** |
| Pure-Python vs LightGBM | max abs probability difference **2.67e-08** (< 1e-6) |
| Planner decisions agreement | **5/5** representative profiles |
| Missingness rule accuracy / documented-care invariant | **1.0** / **True** |
| Figures rendered | **8** |
| Cell errors | **0** |
| Wall-clock / peak RSS / latency | **60.1 s** / **667.3 MB** / **4.69 ms per profile** |
| PetFinder competition source | not attached (`False`) — previously computed aggregate counts used and labelled, as designed |
| Non-fatal warnings | 432 scikit-learn `UserWarning` lines (feature-name warning from numpy-array prediction; benign) + 2 nbconvert `SyntaxWarning`; **0 errors** |

**Environment differences and compatibility:** Kaggle used Python 3.13 / LightGBM 4.6.0 / pandas 2.3.3 vs local Python 3.12 / LightGBM 4.7.0 / pandas 3.1.2 (plus numpy/sklearn/matplotlib differences). **No code changes were needed**; every reproduced metric, parity number, planner decision and figure count is identical to the local run. The notebook's discrepancy assertion (`< 0.002`) passed with 0.0.

**Kaggle execution notes:** `kaggle kernels pull` returns the notebook *source* plus metadata (89 KB, no outputs); the executed outputs/figures live on Kaggle version 1, and the full Kaggle execution log (`kernels logs`) is preserved locally as evidence (0 secret strings, 0 local paths).

## 4. Dataset packaging and licensing summary

- **Private Kaggle dataset:** `hmarquardt/pawdividend-care-runway-data` (https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data) · snapshot `v1.0.0` · 16 snapshot files (98.0 MB) + `DATASET_README.md` + `SOURCE_CHECKSUMS.json`; uploaded flat with `--keep-tabular` and listed back with matching names and byte sizes.
- **Included (redistribution-established):** Austin intakes/outcomes (public domain), Long Beach intakes/outcomes (**CC BY 4.0** — attribution City of Long Beach Animal Care Services), Louisville intake/outcome (**PDDL 1.0**), Karlan & List (2007) `AER merged.dta` (**CC0 1.0**), harmonised three-shelter parquet (249,262 episodes; derived only from those three), public aggregate evidence JSON (`pawdividend_agg_*.json`), and the MIT-licensed deployed model artifact (335,747 bytes).
- **Excluded:** Sonoma & Dallas raw records (Terms of Use / no licence field; aggregates only with lawful reproduction instructions); PetFinder.my competition records/images/identifiers/weights; credentials; production API.
- **Checksums:** SHA-256 in `artifacts/public/phase6d_dataset_manifest.json` + dataset `SOURCE_CHECKSUMS.json`; embedded in the notebook; **verified 16/16 on Kaggle**.
- **Retrain verification:** staged snapshot retrains the release candidate with **max abs metric difference 0.0**.

## 5. Kaggle execution — completed run and privacy posture

| Item | Value |
|---|---|
| Dataset URL | https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data |
| Notebook URL | https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook |
| Executed version identifier | **1** (`Kernel version 1 successfully pushed`) |
| Execution status | **COMPLETE** (polled `KernelWorkerStatus.RUNNING` → `COMPLETE`) |
| Privacy | Notebook metadata `is_private: true`; dataset created without `--public` (private); neither made public nor submitted |
| Environment | Kaggle CPU notebook; internet disabled; accelerator none; image digest recorded in evidence |
| Runtime recorded | 60.1 s notebook wall-clock; 667.3 MB peak RSS |
| Evidence artifact | `artifacts/public/phase6d_kaggle_execution.json` (12/12 checks) + `phase6d_kaggle_execution_log.txt` |

**Not executed (owner-only, prepared in sync guide §6):** making the dataset/notebook public, accepting competition rules/attaching the competition source, and submitting to the competition. No credentials were stored or committed; OAuth credentials live only in the owner's Kaggle CLI configuration.

## 6. Verification performed in this phase

| Check | Result |
|---|---|
| Local notebook execution (clean kernel) | 0 errors; 8 figures; 20.6 s; 727.3 MB |
| Local notebook evidence validator (`scripts/66`) | **8/8 checks passed** |
| Kaggle execution evidence (`scripts/68`) | **12/12 checks passed** |
| Repo test suite | **159 passed** (includes 6 Phase 6D checks; Playwright E2E included) |
| Release verifier (`scripts/31`) | passed, 0 errors |
| Git history audit (`scripts/32`) | passed, 0 findings |
| Elastic Banana web standards test | passed (in suite) |
| Application code unchanged | no diff under `src/` or `deploy/` since deployed commit `06cb9ab6`; `scripts/44` 6/6 |

## 7. Consistency across artefacts

Write-up (~1,390 words), model card, judge README, notebook verification procedure, sync guide and the 6C video storyboard amendment reference the same claims: internal Brier **0.1735** / AUROC **0.8154** / MAE **16.89 d** vs AJ 0.2316 / 0.5757 / 21.75 d; Sonoma 0.1225 / 0.8630 and **Dallas 0.3610 / 0.6263 (4.1% predicted vs 39.6% observed)** as previously computed external evidence; no Malaysian validation; no measured donation/adoption/welfare uplift; responsible abstention and operator control; compact pure-Python inference (336 KB, ~2.2–4.7 ms/profile depending on host).

## 8. Residual limitations and open items

- Kaggle runtime/library versions differ from the local environment; here outputs were identical, and the notebook asserts `< 0.002` metric discrepancy with versions printed for any future run.
- Dataset version pinning is by embedded SHA-256 (CLI metadata cannot pin a dataset version).
- PetFinder.my exploration uses previously computed aggregate counts unless the owner attaches the competition source (restricted access; requires accepting rules).
- US data only; no Malaysian validation; external Dallas calibration failure; missingness as shelter fingerprint; 84-day horizon; operator-supplied costs; no measured real-world uplift.
- Video production remains paused at the owner creative/soundtrack gate; the 6C storyboard amendment stands.
- Public release and competition submission remain untriggered; the repository remains private.

## 9. Evidence index

| Item | Path |
|---|---|
| Final notebook (local executed copy) | `notebooks/pawdividend_competition_notebook.ipynb` (local executed sha256 `ea3e8071389e0e0d…`; Kaggle source pulled separately) |
| Notebook builder | `scripts/63_build_phase6d_notebook.py` |
| Dataset staging builder | `scripts/64_phase6d_build_dataset.py` |
| Kaggle sync helper | `scripts/65_kaggle_sync.py` |
| Notebook evidence validator | `scripts/66_validate_phase6d_notebook.py` |
| Provenance renderer | `scripts/67_render_dataset_provenance.py` |
| Kaggle execution recorder | `scripts/68_record_kaggle_execution.py` |
| Dataset manifest (machine-readable) | `artifacts/public/phase6d_dataset_manifest.json` |
| Dataset provenance & licensing manifest | `research/phase6d-dataset-provenance.md` |
| Notebook build record | `artifacts/public/phase6d_notebook_build.json` |
| Local notebook execution evidence | `artifacts/public/phase6d_notebook_execution.json` |
| Kaggle execution evidence | `artifacts/public/phase6d_kaggle_execution.json` |
| Kaggle execution log (preserved) | `artifacts/public/phase6d_kaggle_execution_log.txt` |
| Sync guide | `doc/kaggle-sync-and-reproducibility-guide.md` |
| Tests | `tests/test_phase6d_release.py` (6 tests) |

**Gate:** completed at the **final competition evidence acceptance gate**. Repository private; notebook and dataset private; nothing submitted; no application changes; no deployment; no video produced.
