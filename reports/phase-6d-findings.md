# Phase 6D — final competition notebook, Kaggle synchronisation and execution status

**Date:** 2026-12-18 · **Status: STOPPED AT THE FINAL COMPETITION EVIDENCE ACCEPTANCE GATE.** Application frozen (no code/config/deploy change in this phase); repository private; notebook and dataset kept private; no Kaggle submission; no public release; no video production resumed.

> **Critical status:** the final notebook was built and executed **locally from a clean kernel** with exact reproduction (see §3). **Kaggle-hosted execution has not yet happened**: this host has no Kaggle credentials (no OAuth session, no `KAGGLE_API_TOKEN`, no `~/.kaggle/access_token`; the official CLI reports *“Authentication required”*). Consequently the **private Kaggle notebook URL and executed version identifier cannot be delivered until the owner authorises Kaggle access**. Exact owner instructions, a ready-to-run helper and the pre-built metadata are provided (§5). No credentials were created, stored, printed or committed.

## 0. Deliverables

| Deliverable | Status | Path |
|---|---|---|
| Final competition notebook | **Delivered** — 36 cells, 8 figures, trains the Care Runway model inside the notebooks, executed locally with 0 errors | `notebooks/pawdividend_competition_notebook.ipynb` |
| Kaggle synchronisation & reproducibility guide | **Delivered** | `doc/kaggle-sync-and-reproducibility-guide.md` |
| Dataset provenance & licensing manifest | **Delivered** | `research/phase6d-dataset-provenance.md` + `artifacts/public/phase6d_dataset_manifest.json` |
| Private Kaggle notebook URL + executed version identifier | **Pending owner Kaggle authorisation** | record via `scripts/65_kaggle_sync.py --record-url … --record-version … --record-status …` → `artifacts/public/phase6d_kaggle_execution.json` |
| Execution logs and reproduced metrics | **Local evidence delivered**; Kaggle logs pending the authorised run | `artifacts/public/phase6d_notebook_execution.json`, `artifacts/public/phase6d_notebook_build.json` |
| Findings report | **Delivered** | this file |

## 1. GitHub ↔ Kaggle integration investigation

**Native two-way GitHub synchronisation (evaluated):** in the Kaggle notebook editor **File → Link to GitHub** (the dialog is labelled *Save to GitHub* in some UI versions) authorises the Kaggle GitHub app and lets the user choose the **repository**, **branch** and **notebook path** (our path: `notebooks/pawdividend_competition_notebook.ipynb` on `main` in `hmarquardt/pawdividend`). After linking, **Save Version** / **Save & Run All** pushes to that path (dialog offers repository, branch, file name, commit message) and a pull/push link panel is available. Assessment: convenient for viewing, but saving in Kaggle can overwrite the GitHub file, conflict semantics are undocumented, and execution outputs may be pushed back — **GitHub remains the single source of truth** and Kaggle-side edits are not accepted; we do not automatically synchronise Kaggle changes back to `main`.

**Official Kaggle CLI (evaluated; installed v2.2.5):** repeatable, auditable mechanism for the definitive run.
- Auth: `kaggle auth login` (OAuth, recommended), or `KAGGLE_API_TOKEN` env var, or `~/.kaggle/access_token`. Never stored/committed here.
- Dataset: `kaggle datasets create|version -p <dir> --keep-tabular` (metadata `dataset-metadata.json`; directories are **skipped by default**, hence the **flat** 16-file snapshot; `--keep-tabular` preserves byte-level checksums).
- Kernel: `kaggle kernels push -p <dir> --timeout 10800` (runs on Kaggle), `--no-run` (save only), `kaggle kernels status`, `kernels logs`, `kernels output -p <dir>`, `kernels pull -m`. Kernel metadata `kernel-metadata.json`: `is_private: true`, `enable_gpu: false`, `enable_internet: false`, `dataset_sources`, optional `competition_sources`.
- Limitation: kernel metadata cannot pin a dataset version number; the notebook verifies embedded SHA-256 values and fails closed instead.

**Recommended workflow (no CI infrastructure added):** build snapshot + notebook locally from GitHub → `scripts/65_kaggle_sync.py --push-dataset` → `--push-kernel` (CPU, private) → `--wait --status --collect` → `--record-*` to write the Kaggle URL / version / environment / runtime into `artifacts/public/phase6d_kaggle_execution.json`. Full commands and troubleshooting: `doc/kaggle-sync-and-reproducibility-guide.md`.

## 2. Final competition notebook — structure and narrative

`notebooks/pawdividend_competition_notebook.ipynb` (36 cells: 18 markdown, 18 code; 8 figures; deterministic builder `scripts/63_build_phase6d_notebook.py`). Sections:

1. **The fundraising problem and research hypotheses** — H1–H6 outcomes and evidence-class table; product decisions.
2. **PetFinder.my dataset exploration** — aggregate counts only: live if competition data is attached through authorised access, otherwise previously computed aggregate table (restricted records never redistributed).
3. **Donor-matching experiments and rejection of personalised targeting** — Karlan & List (2007) arms and response rates computed live from the CC0 microdata; deterministic-split two-part RFM check vs arm-mean baseline; frozen-holdout Holm p-values from the public aggregate artifact.
4. **External shelter data: licences, acquisition and harmonisation** — licence/redistribution table, raw CSV row counts, harmonised episode counts, event definitions, missingness table.
5. **Care Runway release model: training (executed)** — 180,371 training episodes → 576,667 weekly rows; 500 trees; feature importance figure; equal shelter weights; frozen hyperparameters.
6. **Chronological validation and statistical baselines (executed)** — model vs pooled and domain-local Aalen–Johansen baselines; macro/per-shelter/per-species tables; coverage distinction; discrepancy check vs recorded Phase 6B evidence.
7. **External-domain performance, calibration failure, missingness and honest error analysis** — Sonoma/Dallas as clearly labelled previously computed aggregate evidence; missingness shelter-identity screen (accuracy 1.0); fixed-profile sensitivity table (7 scenarios); forced-missing robustness across the evaluation cohorts with figure.
8. **Compact export and numerical parity (executed)** — compact trees (336 KB); pure-Python vs LightGBM parity; retrained vs deployed artifact comparison; pure-Python latency.
9. **Fundraising-target calculation, uncertainty handling, abstention and manual budgeting (executed)** — five representative profiles, complete recommendation, non-material/material partial sensitivity, low-information abstention with manual budget (30 × RM25 = RM750), horizon-limited unreached p90 (null, never day 84), cumulative-incidence figure.
10. **What the model does not decide** — documented-care rules; order invariant to model scores over 100 random permutations.
11. **Limitations, claims discipline and work not done** — no Malaysian validation, no measured uplift, horizon/missingness/cost caveats.
12. **Appendix** — reproducibility contract, dataset table, exclusions, execution record cell.

**Primary model training and validation are executable** (not merely displayed). Previously computed aggregate evidence is explicitly distinguished in the text and tables. No Malaysian predictive-validation or measured-fundraising claims.

## 3. Local clean-kernel execution — evidence and comparison with the deployed artifact

`PAWDIVIDEND_KAGGLE_DATA` pointed at the staged snapshot; `jupyter nbconvert --execute`; environment: Python 3.12.13, macOS arm64, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, **lightgbm 4.7.0**, matplotlib 3.11.2, seed 42.

| Check | Result |
|---|---|
| Cell errors | **0 / 36 cells** |
| Figures rendered | **8** |
| Wall-clock / peak RSS | **20.6 s / 727.3 MB** (CPU only, no internet, no paid API) |
| Training | 180,371 episodes → 576,667 weekly rows; 500 trees; **3.0 s** |
| Adoption Brier 84 d (internal macro) | **0.1735** (recorded Phase 6B: 0.1735) |
| Adoption AUROC 84 d | **0.8154** (recorded: 0.8154) |
| Duration MAE | **16.8867 days** (recorded: 16.8867) |
| Max absolute discrepancy vs recorded Phase 6B metrics | **0.0** |
| Retrained compact model vs deployed Phase 6C artifact max abs probability difference | **0.0** |
| Pure-Python vs LightGBM max abs probability difference | **2.67e-08** |
| Pure-Python latency | **2.21 ms per profile** |
| Planner decisions agree (retrained vs deployed) | **5 / 5** representative profiles |
| Missingness rule accuracy | **1.0** |
| Raw-file checksum verification | **16 / 16 snapshot files verified; notebook fails closed** |
| Embedded local paths / credentials | **none** |

**Discrepancy analysis:** none locally — the notebook retrains the identical deployed model and exports the same compact tree representation. On Kaggle, a different LightGBM version could move the fourth decimal; the notebook asserts metric discrepancy `< 0.002` against the recorded evidence and prints the values/versions so any difference must be recorded and explained before acceptance.

## 4. Dataset packaging and licensing summary

- **Kaggle dataset id:** `hmarquardt/pawdividend-care-runway-data` · **snapshot `v1.0.0`** · **16 flat files, 98.0 MB** (`build/kaggle/pawdividend-care-runway-data`, gitignored; rebuilt by `scripts/64_phase6d_build_dataset.py`).
- **Included (all redistribution-established):** Austin intakes/outcomes (public domain), Long Beach intakes/outcomes (**CC BY 4.0** — attribution City of Long Beach Animal Care Services), Louisville intake/outcome (**PDDL 1.0**), Karlan & List (2007) `AER merged.dta` (**CC0 1.0**), harmonised three-shelter episodes (249,262; derived only from those three), public aggregate evidence JSON (`pawdividend_agg_*.json`), and the MIT-licensed deployed model artifact `pawdividend_model_care_runway_release_v1.json` (335,747 bytes).
- **Excluded:** Sonoma County (County Terms of Use — no explicit open licence) and Dallas (no licence field) **raw records** — external aggregate metrics only, documented lawful local reproduction; PetFinder.my competition records/images/identifiers/weights (authorised Kaggle access only); no credentials; no production API dependency.
- **Checksums:** SHA-256 recorded in `artifacts/public/phase6d_dataset_manifest.json` and dataset `SOURCE_CHECKSUMS.json`, embedded in the notebook (`EXPECTED_SHA256`); any mismatch aborts execution.
- **Retrain verification (script 64):** staged snapshot retrains the release candidate with **max abs metric difference 0.0** (`reproduced_within_1e-6: true`).
- **Kaggle licence field:** `other` (mixed per-file licences documented in description, `DATASET_README.md`, `SOURCE_CHECKSUMS.json` and `research/phase6d-dataset-provenance.md`).

## 5. Kaggle execution — blocked on owner authorisation (exact instructions)

The sync helper was exercised against the installed CLI and recorded the state in `artifacts/public/phase6d_kaggle_execution.json` (`auth_check_failed`, detail: `not authenticated`). Prepared staging:

- Dataset staging: `build/kaggle/pawdividend-care-runway-data/` (`dataset-metadata.json` id `hmarquardt/pawdividend-care-runway-data`, title, subtitle, description, licences, keywords).
- Kernel staging: `build/kaggle/pawdividend-competition-notebook/` (`kernel-metadata.json`: id `hmarquardt/pawdividend-competition-notebook`, title `PawDividend competition notebook`, `is_private: true`, `enable_gpu: false`, `enable_internet: false`, `dataset_sources: ["hmarquardt/pawdividend-care-runway-data"]`).

**Owner steps (full detail in `doc/kaggle-sync-and-reproducibility-guide.md` §5):**

1. Authenticate the CLI: `.venv/bin/kaggle auth login` (browser OAuth) **or** create a token at https://www.kaggle.com/settings/api and set `KAGGLE_API_TOKEN` / save `~/.kaggle/access_token` (never commit it).
2. If your Kaggle username is not `hmarquardt`: `.venv/bin/python scripts/65_kaggle_sync.py --rewrite-slugs <username> --kaggle-username <username>`.
3. Verify: `.venv/bin/python scripts/65_kaggle_sync.py --check-auth`.
4. Upload the dataset: `.venv/bin/python scripts/65_kaggle_sync.py --push-dataset --kaggle-username <username>`.
5. Push and execute the private notebook on Kaggle CPU: `.venv/bin/python scripts/65_kaggle_sync.py --push-kernel --timeout 10800 --kaggle-username <username>`.
6. Wait, inspect and collect: `--wait --status`, `--collect` (logs/outputs/pulled executed notebook under `build/kaggle/`).
7. Record the required identifiers: `--record-url "https://www.kaggle.com/code/<username>/pawdividend-competition-notebook" --record-version "<executed version>" --record-status COMPLETE --record-environment "Kaggle CPU, internet off" --record-runtime-seconds "<from final cell>"`, then commit `artifacts/public/phase6d_kaggle_execution.json`.
8. Optional PetFinder live aggregate: attach `petfinder-adoption-prediction` via Kaggle's authorised competition input (requires accepting rules); the notebook runs without it.

**Do not** make the notebook/dataset public, submit to the competition, or expose credentials before the owner accepts the accepted evidence gate. Public-release steps are prepared but not executed (sync guide §6).

## 6. Verification performed in this phase

| Check | Result |
|---|---|
| Notebook local execution (clean kernel) | 0 errors; 8 figures; 20.6 s; 727 MB |
| Notebook evidence validator (`scripts/66`) | **8/8 checks passed** |
| Repo test suite | **158 passed** (includes 5 new Phase 6D checks; Playwright E2E included) |
| Release verifier (`scripts/31`) | passed, 0 errors |
| Git history audit (`scripts/32`) | passed, 0 findings |
| Elastic Banana web standards test | passed (in suite) |
| Application code unchanged | no diff under `src/` or `deploy/` since the Phase 6C deployment commit `06cb9ab6` |
| Kaggle CLI helper | `--check-auth` cleanly reports missing auth; state recorded |

## 7. Consistency across artefacts

Write-up (`reports/phase-5a-final-writeup.md`, ~1,390 words), model card (`doc/care-runway-model-card.md`), judge README (`reports/phase-5a-judge-readme.md`), notebook verification procedure and the approved video storyboard amendment all reference the same claims: internal Brier 0.1735 / AUROC 0.8154 / MAE 16.89 d vs AJ 0.2316 / 0.5757 / 21.75 d; Sonoma 0.1225 / 0.8630 and **Dallas 0.3610 / 0.6263 (4.1% predicted vs 39.6% observed)** as previously computed external evidence; no Malaysian validation; no measured donation/adoption/welfare uplift; responsible abstention and operator control; compact pure-Python inference (336 KB, ~2.2–2.4 ms/profile).

## 8. Residual limitations and open items

- **Kaggle execution, private Kaggle notebook URL and executed version identifier are pending owner authorisation** — the only unmet deliverable in this phase.
- Kaggle runtime/library versions (especially LightGBM) may differ; the notebook asserts a <0.002 metric discrepancy against recorded evidence and prints versions for investigation.
- Dataset version pinning is by embedded SHA-256 (the CLI metadata cannot pin a dataset version).
- PetFinder.my exploration live counts require the owner to attach the competition source (restricted access); otherwise previously computed aggregates are shown and labelled.
- US data only; no Malaysian validation; external Dallas calibration failure; missingness as shelter fingerprint; 84-day horizon; operator-supplied costs; no measured real-world uplift.
- Video production remains paused at the owner creative/soundtrack gate; the 6C storyboard amendment stands.

## 9. Evidence index

| Item | Path |
|---|---|
| Final notebook | `notebooks/pawdividend_competition_notebook.ipynb` (sha256 `ea3e8071389e0e0d…`) |
| Notebook builder | `scripts/63_build_phase6d_notebook.py` |
| Dataset staging builder | `scripts/64_phase6d_build_dataset.py` |
| Kaggle sync helper | `scripts/65_kaggle_sync.py` |
| Notebook evidence validator | `scripts/66_validate_phase6d_notebook.py` |
| Provenance renderer | `scripts/67_render_dataset_provenance.py` |
| Dataset manifest (machine-readable) | `artifacts/public/phase6d_dataset_manifest.json` |
| Dataset provenance & licensing manifest | `research/phase6d-dataset-provenance.md` |
| Notebook build record | `artifacts/public/phase6d_notebook_build.json` |
| Notebook execution evidence | `artifacts/public/phase6d_notebook_execution.json` |
| Kaggle execution state (auth blocked) | `artifacts/public/phase6d_kaggle_execution.json` |
| Sync guide | `doc/kaggle-sync-and-reproducibility-guide.md` |
| Tests | `tests/test_phase6d_release.py` (5 tests) |

**Gate:** stopped at the **final competition evidence acceptance gate**. Repository private; nothing submitted; no application changes; no deployment; no video produced.
