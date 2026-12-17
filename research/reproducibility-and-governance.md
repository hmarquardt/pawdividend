# Reproducibility and Data Governance Standard

**Project:** PetFinder.my AI Fur Good (Phase 0A Research Foundation)  
**Scope:** Local research scripts, aggregate public artifacts, external open datasets, and competition compliance boundaries.

---

## 1. Deterministic Seeding & Experiment Identity

- **Global seed:** `GLOBAL_SEED = 42` defined in `src/aifurgood/config.py`.
- **Per-experiment seed derivation:** `derive_seed(experiment_id, base_seed=42)` hashes `f"{base_seed}:{experiment_id}"` with SHA-256 and takes the first 4 big-endian bytes as an unsigned 32-bit integer.
- **Experiment IDs:** Formatted as `EXP-XXX` (or `EXP-XXX-variant`), mapped to a single hypothesis (`H1`–`H6`) and validated against `research/experiment-result-schema.json`.

## 2. Dataset Checksums & Provenance Tracking

- All raw competition CSVs, lookup tables, `doc/` files, and acquired external datasets have SHA-256 (and MD5 where published by upstream repositories) recorded in:
  - `artifacts/public/dataset_checksums.json`
  - `artifacts/public/external_data_manifest.json`
- Media/JSON directories (`train_images/`, `test_images/`, `train_metadata/`, `test_metadata/`, `train_sentiment/`, `test_sentiment/`, Pawpularity `train/`, `test/`) are tracked via deterministic structural SHA-256 digests (`file_count`, `total_bytes`, sorted `(relative_path, size_bytes)` hash).
- Original downloaded files in `data/petfinder-adoption-prediction/` and `data/petfinder-pawpularity-score/` are treated as immutable read-only inputs.

## 3. Environment Dependency Locking

- Python runtime pinned via `.python-version` (`3.12`) and `pyproject.toml` (`requires-python = ">=3.12,<3.13"`).
- Exact package graph locked in `uv.lock`.
- Hardware architecture (`arm64`), OS, Python build, package versions, and `uv.lock` SHA-256 are exported to `artifacts/public/environment_lock_summary.json`.
- Apple Silicon native OpenMP runtime (`libomp` via Homebrew) verified for LightGBM.

## 4. Model Evaluation Conventions & Leakage Prevention

- **Adoption Prediction (`H1`, `H3`):**
  - Strictly use `StratifiedGroupKFold(n_splits=5, group='RescuerID', stratify='AdoptionSpeed')`.
  - `PetID` and `RescuerID` are excluded from model feature matrices (`src/aifurgood/eda_adoption.py::get_safe_pre_outcome_features`).
  - `AdoptionSpeed` is modeled as ordinal or interval/right-censored survival windows (`0d`, `1–7d`, `8–30d`, `31–90d`, `>100d` censored), never as continuous days.
- **Pawpularity (`H2`):**
  - Strictly use `StratifiedGroupKFold(n_splits=5, group='near_dup_cluster', stratify='Pawpularity_decile')` so exact/near-duplicate image clusters never span train and validation folds.
- **Karlan & List (`H4`):**
  - Freeze a deterministic donor-level split before fitting; use IPW / doubly robust off-policy estimators with bootstrap/analytic uncertainty intervals.
- **No false cross-dataset joining:** Predicted Pawpularity `p_hat(x)` scored on Adoption images is labeled `derived` (or `synthetic` in simulation scenarios), never `observed` engagement.

## 5. Restricted Data vs. Publishable Results Separation

| Zone | Paths | Git Status | Contents Permitted |
|---|---|---|---|
| **Restricted Raw Data** | `data/petfinder-*` | `.gitignore`d (NEVER committed) | Original Kaggle competition CSVs, images, JSONs |
| **Acquired Open Data** | `data/external/` | `.gitignore`d (NEVER committed) | Downloaded CC0 / Public Domain external files (`karlan_list_2007`, `austin_animal_center`) |
| **Private Diagnostics** | `artifacts/private/` | `.gitignore`d (NEVER committed) | Per-record diagnostic lists, duplicate pair indices, anonymized cluster lists |
| **Publishable Aggregates** | `artifacts/public/`, `reports/`, `research/`, `notebooks/` | Tracked in local Git | Aggregate counts, proportions, quantiles, correlations, CV metrics, schemas, PNG charts |

Automated tests in `tests/test_leakage_guards.py` scan all publishable directories (`reports/`, `research/`, `artifacts/public/`, `notebooks/`) against sampled competition `PetID`s/`RescuerID`s and PII regexes (emails, Malaysian phone patterns) to fail fast if any raw record leaks.

## 6. Code Licensing vs. Competition Data Licensing

- **Original code & documentation authored in this repo:** Intended for **OSI-approved open-source release** (e.g., `MIT` as declared in `pyproject.toml`, with open documentation license such as CC BY 4.0) if submitted as a winning/public hackathon entry.
- **Competition datasets (`petfinder-adoption-prediction`, `petfinder-pawpularity-score`):** Governed by Kaggle competition rules (**noncommercial research/competition use only; no redistribution to unregistered third parties**). They MUST remain strictly local / inside authorized Kaggle kernels and MUST NEVER be pushed to GitHub, Hugging Face, external LLM APIs, or live web demo buckets.
- **Trained model artifacts:** Before any public deployment or open-source release of trained weights, confirm whether Kaggle competition data rules allow distributing weights trained on competition images/text, or whether public demo deployments must rely on synthetic fixtures or separately licensed open data.
