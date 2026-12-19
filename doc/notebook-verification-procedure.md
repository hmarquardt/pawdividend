# Notebook verification procedure (restart-and-run, Kaggle or local)

Purpose: prove that the competition notebook runs cleanly from a clean kernel, reproduces the reported metrics and figures, and retrains the shipped Care Runway model from checksum-verified public data.

**Phase 6G public release status:** the release notebook `notebooks/pawdividend_competition_notebook.ipynb` is built by `scripts/63_build_phase6d_notebook.py` against the public release dataset `hmarquardt/pawdividend-care-runway-data-release` (snapshot `v1.1.0`, 16 files, 47.7 MB). Local clean-kernel run: 0 errors, 36 cells, 8 figures, 24.3 s, 609.3 MB peak RSS, `snapshot verified: 16 files | 47.7 MB`, metrics identical (max discrepancy 0.0; retrained vs deployed artifact 0.0; pure-Python vs LightGBM 2.67e-08) — evidence `artifacts/public/phase6d_notebook_execution.json`. **Kaggle-hosted executed release:** public notebook `hmarquardt/pawdividend-competition-notebook-release` **version 1, status COMPLETE**, CPU, internet off, accelerator none — 69.2 s wall-clock, 677.2 MB peak RSS, 8 figures, 0 errors, 16/16 checksums, metrics identical — evidence `artifacts/public/phase6g_release_kaggle_execution.json` and `phase6g_release_kaggle_execution_log.txt` (13/13 checks). Kaggle ran Python 3.13.18 / LightGBM 4.6.0 / pandas 2.3.3 with no compatibility changes. Earlier Phase 6D/6F private executions remain recorded in `reports/phase-6d-findings.md` and `reports/phase-6f-findings.md`.

## Which notebook

| File | Role |
|---|---|
| `notebooks/pawdividend_competition_notebook.ipynb` | **Final competition notebook (Phase 6D).** 36 cells, 8 figures. Full research narrative: problem and hypotheses; PetFinder.my aggregate exploration; Karlan–List donor-matching experiment (re-executed from CC0 microdata + previously computed frozen-holdout evidence); external shelter acquisition/harmonisation verification; **actual training of the Care Runway release model** (Austin + Long Beach + Louisville); chronological validation vs Aalen–Johansen baselines; external-domain limits, calibration failure, missingness sensitivity and forced-missing robustness; compact export + numerical parity; planner targets, abstention and manual budgeting; funding-rule separation; limitations; reproducibility appendix. |
| `notebooks/phase_5a_competition_notebook.ipynb` | Previous Phase 5A/5B/6C draft (30 cells, advisory comparator + funding rules + planner from artifact). Kept for provenance; **superseded** by the Phase 6D notebook for submission. |
| `notebooks/phase_2b_austin_reproducible.ipynb` | Backing study (same protocol, no figures). Historical. |
| `notebooks/phase_1_kaggle_reproducible.ipynb` | Historical, marked **SUPERSEDED**. |
| `notebooks/phase_0a_eda.ipynb`, `phase_0b_analysis.ipynb` | Research record; not submission artifacts. |

## Inputs (final notebook)

The final notebook consumes the **versioned Kaggle dataset snapshot** `hmarquardt/pawdividend-care-runway-data-release` `v1.1.0` (built by `scripts/64_phase6d_build_dataset.py`; 16 flat files, 47.7 MB; raw CSVs sanitised to harmonisation-required columns — see `reports/phase-6f-dataset-privacy-audit.md`; provenance `research/phase6d-dataset-provenance.md`, manifest `artifacts/public/phase6d_dataset_manifest.json`):

- Raw redistributable sources: Austin intakes/outcomes (public domain), Long Beach intakes/outcomes (CC BY 4.0), Louisville intake/outcome (PDDL 1.0), Karlan & List (2007) `AER merged.dta` (CC0).
- Derived: `pawdividend_shelter_episodes_three_shelters.parquet` (249,262 harmonised episodes from the three training shelters only).
- Public aggregate evidence JSON (`pawpularity`/`adoption`/`causal`/Phase 6B validation/ablation/Phase 6A.1 aggregates) and the deployed compact model artifact.
- Optional: PetFinder.my competition `train.csv` via Kaggle's authorised competition source (`competition_sources`), used only for aggregate counts. Restricted records are never redistributed; Sonoma and Dallas raw records are not included.

Every file's SHA-256 is embedded in the notebook at build time; the notebook **fails closed** on any mismatch. Locally point at the staged dataset with `PAWDIVIDEND_KAGGLE_DATA`; on Kaggle it is found under `/kaggle/input/`.

## A. Local run (clean kernel)

```bash
cd ~/aifurgood
python scripts/64_phase6d_build_dataset.py --kaggle-username hmarquardt   # if staging is absent
python scripts/63_build_phase6d_notebook.py --kaggle-username hmarquardt  # clean notebook + kernel metadata
PAWDIVIDEND_KAGGLE_DATA="$PWD/build/kaggle/pawdividend-care-runway-data-release" \
  .venv/bin/python -m jupyter nbconvert --to notebook --execute \
  notebooks/pawdividend_competition_notebook.ipynb \
  --output /tmp/phase6d_executed.ipynb --ExecutePreprocessor.timeout=1800
cp /tmp/phase6d_executed.ipynb notebooks/pawdividend_competition_notebook.ipynb
.venv/bin/python scripts/66_validate_phase6d_notebook.py
```

Or open in Jupyter/VS Code with the project virtualenv, set `PAWDIVIDEND_KAGGLE_DATA`, and choose **Restart Kernel and Run All Cells**. Expected runtime is a few minutes on CPU; no GPU, no internet, no paid API, no production API.

## B. Kaggle run (definitive; private during verification)

Use the repeatable CLI path in `doc/kaggle-sync-and-reproducibility-guide.md`:

1. Authenticate (`kaggle auth login` or `KAGGLE_API_TOKEN`).
2. Upload dataset snapshot (`scripts/65_kaggle_sync.py --push-dataset`) — creates or versions `hmarquardt/pawdividend-care-runway-data-release`.
3. Push the private notebook (`--push-kernel --timeout 10800`): CPU, internet off, accelerator none, dataset attached, `is_private: true`.
4. Wait/collect (`--wait --status --collect`) and record the private URL, executed version identifier and environment with `--record-*`.
5. Optional: attach the PetFinder.my competition dataset in the Kaggle UI (requires owner rule acceptance) for live aggregate counts.
6. Keep the notebook and dataset private until the owner accepts the final competition evidence gate. Making them public and submitting are separate, owner-only steps.

## C. What a correct run prints

| Quantity | Expected (release candidate) |
|---|---|
| Training rows | 180,371 episodes → 576,667 weekly person-period rows; 500 trees |
| Internal chronological adoption Brier 84 d | **0.1735** |
| Internal chronological adoption AUROC 84 d | **0.8154** |
| Care-duration MAE | **16.89 days** |
| Central-80 coverage / target-80 coverage | **0.9121 / 0.8206** |
| Pinball loss q80 | **6.9686** |
| Baselines (macro) | Pooled 3-shelter AJ: 0.2316 / 0.5757 / 21.75 d / 9.47; domain-local AJ: 0.2283 / 0.5967 / 21.77 d / 9.59 |
| Max discrepancy vs recorded Phase 6B evidence | **0.0** |
| Retrained compact model vs deployed artifact max |Δ probability| | **0.0** |
| Pure-Python vs LightGBM max |Δ probability| | **< 1e-6** (observed 2.67e-08) |
| Planner decisions agreement (retrained vs deployed) | **5/5** representative profiles |
| Advisory comparator (secondary, Part 2) | AUROC **0.7372**, Brier **0.2050** unseen 2021–2022 (forward 0.7372 / 0.2042) |
| Missingness rule accuracy | **1.0** |
| External Sonoma / Dallas (previously computed aggregate) | Sonoma 0.1225 / 0.8630; **Dallas 0.3610 / 0.6263 (adoption 4.1% pred vs 39.6% obs, bias +18.5 d)** |

Library-version differences on Kaggle (LightGBM/sklearn) may move the third decimal; the notebook asserts metric discrepancy `< 0.002` against the recorded evidence and would need investigation/a recorded explanation before acceptance. Figures rendered: 8 (PetFinder aggregate, Karlan arms, feature importance, validation 4-panel, coverage comparison, missingness, robustness, planner cumulative incidence).

## D. Consistency with the deployed product

The notebook retrains in LightGBM and exports compact JSON trees scored in pure Python — the same representation the deployed Phase 6C worker uses (`src/pawdividend/models/care_runway_release_v1.json`, 335,747 bytes). It compares retrained probabilities against that artifact (0.0 difference locally) and reproduces the recorded validation metrics. The deployed application is frozen in Phase 6D; no application code or configuration was changed. The notebook does not call the production API.

## E. Failure log

| Date | Where | What happened | Resolution |
|---|---|---|---|
| 2026-12-18 | Build host | Kaggle CLI reported `Authentication required` (no OAuth session/token present) | Resolved by owner OAuth login; `hmarquardt` authenticated and executed version 1 COMPLETE (snapshot v1.0.0) |
| 2026-12-18 (Phase 6F) | Kaggle CPU (internet off) | Re-ran after dataset privacy sanitisation: snapshot **v1.1.0**, notebook **version 2 COMPLETE** — 60.9 s, 694.9 MB RSS, 8 figures, 0 errors, 16/16 checksums, metrics identical (0.0 discrepancy) | Resolved; 12/12 evidence checks (`artifacts/public/phase6d_kaggle_execution.json`) |
