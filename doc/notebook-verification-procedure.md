# Notebook verification procedure (restart-and-run, Kaggle or local)

Purpose: prove that the public notebook reproduces the advisory comparator's reported numbers from a clean kernel. The competition asks for a public notebook that runs end to end; this procedure is how the owner confirms it before publishing. **Local validation (Phase 6C, 2026-12-18): the refreshed notebook executed end to end with 0 errors (30 cells, 6 figures), reproduced the Phase 5A advisory metrics, and reproduced the shipped Care Runway Planner outputs (`artifacts/public/phase6c_notebook_validation.json`; original Phase 5A record remains at `artifacts/public/phase5a_notebook_validation.json`).** **Not yet executed on Kaggle** — a Kaggle run from the owner is still the final check.

## Which notebook

| File | Role |
|---|---|
| `notebooks/phase_5a_competition_notebook.ipynb` | **The Phase 5A submission notebook.** Three clearly separated layers (research-only snapshots, advisory comparator, funding rules), Austin 30-day non-adoption reproduction with baselines + logistic regression + LightGBM, calibration/error review, five figures, and a funding-allocation separation check. |
| `notebooks/phase_2b_austin_reproducible.ipynb` | Backing study / previous candidate (same protocol, no figures). Keep for provenance; do not submit unless the owner prefers it. |
| `notebooks/phase_1_kaggle_reproducible.ipynb` | Historical, marked **SUPERSEDED**; do not submit. |
| `notebooks/phase_0a_eda.ipynb`, `phase_0b_analysis.ipynb` | Research record; not submission artifacts. |

## Inputs

Two frozen public CSVs (City of Austin Animal Center intake and outcome records, public domain):

| File | SHA-256 (the notebook refuses any other file) |
|---|---|
| `aac_intakes_2013_2025.csv` | `51c698410c2f8d45dc1e137d1349178c458064d05495f83fb4faa0d19f31a879` |
| `aac_outcomes_2013_2025.csv` | `6c4d797df937e0aa51e0857589f5b64fa1fae645f31e3a662e10d2ee644a6c6e` |

Locally they live in `data/external/austin_animal_center/` (not in git). The notebook checks `PAWDIVIDEND_AUSTIN_DATA` first, then searches `/kaggle/input` recursively for a file with the matching name and hash.

**Part 4 (shipped Care Runway Planner) additional inputs** — attach these three public JSON artifacts or set `PAWDIVIDEND_CARE_MODEL` and `PAWDIVIDEND_CARE_ARTIFACTS_DIR`: `src/pawdividend/models/care_runway_release_v1.json`, `artifacts/public/phase6b_release_candidate.json`, `artifacts/public/phase6b_ablation_and_temporal.json`. Part 4 checks the planner arithmetic (e.g. complete Dog 24 mo → 21-day p80 × 2,500 cents = 52,500 cents; horizon-limited profile → p90 `days: None`, `reached_within_horizon: False`), the sensitivity screen (conservative range 87,500–122,500; span 0.333) and the recorded validation metrics; it raises `FileNotFoundError` if the artifacts are missing rather than skipping silently.

## A. Local run

```bash
cd ~/aifurgood
PAWDIVIDEND_AUSTIN_DATA="$PWD/data/external/austin_animal_center" \
  .venv/bin/python -m jupyter nbconvert --to notebook --execute \
  notebooks/phase_5a_competition_notebook.ipynb \
  --output /tmp/phase5a_notebook_check.ipynb --ExecutePreprocessor.timeout=900
```

Or open in Jupyter/VS Code with the project virtualenv, set `PAWDIVIDEND_AUSTIN_DATA` to `data/external/austin_animal_center`, and choose **Restart Kernel and Run All Cells**.

## B. Kaggle run (before publishing)

1. Kaggle → *Datasets* → create a **Private** dataset (e.g. `pawdividend-austin-aac-2013-2025`); upload both CSVs; do not attach PetFinder.my files.
2. Kaggle → *Code* → *New Notebook* → **File → Import Notebook** → upload `phase_5a_competition_notebook.ipynb`.
3. In the notebook settings: **Internet off**, accelerator **None**, attach the dataset above.
4. Confirm the runtime matches `requirements-serving.txt` expectations: `pandas`, `numpy`, `scikit-learn`, `lightgbm` are preinstalled on Kaggle; if a version differs, record it.
5. **Run → Restart & Run All.** Watch for the hash check in cell 2 — a mismatch means the wrong file was attached.
6. Record wall-clock time (expected a few minutes on Kaggle's CPU) and confirm no cell raises.
7. Save a version; note the version number in the write-up or submission notes.
8. Set the notebook to **Public** only at submission time (owner action).

## C. What a correct run prints

Compare against `artifacts/public/phase2c_advisory_model_benchmark.json`:

| Quantity | Expected |
|---|---|
| Forward-window AUROC (30-day non-adoption) | **0.7372** |
| Forward-window Brier | **0.2042** |
| Unseen 2023–2025 AUROC | **0.7372** |
| Unseen 2023–2025 Brier | **0.2050** |
| Baselines | Prevalence baseline and a transparent intake score, both lower than the tree model |

Small differences in the third decimal place can come from library versions (LightGBM/sklearn). If a metric moves by more than 0.002, stop: record versions and do not publish until explained.

The notebook also prints per-species calibration and competing-exit counts, and ends with a fictional rules walkthrough showing that **the funding policy uses no fitted adoption model**.

## D. Consistency with the deployed app

The notebook trains a LightGBM model. The app does **not** run LightGBM: `scripts/26_train_advisory_adoption_model.py` exports the fitted trees to JSON and `src/pawdividend/advisory.py` evaluates them in pure Python. Parity was measured at max |difference| 1.3e-15 (`artifacts/public/phase2c_advisory_model_benchmark.json`). If the notebook is re-run and the exported artifact is regenerated, re-run `scripts/27_benchmark_advisory_model.py` and commit the updated JSON — never edit the numbers by hand.

## E. Failure log

| Date | Where | What happened | Resolution |
|---|---|---|---|
| — | — | Not yet run on Kaggle | Owner action N2 |
