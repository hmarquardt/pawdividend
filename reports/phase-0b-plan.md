# Recommended Phase 0B Execution Plan

**Prerequisite Gate:** Phase 0A complete and all `pytest` integrity/leakage/reproducibility checks green.  
**Objective:** Execute reproducible baseline & causal experiments (`EXP-001` through `EXP-012`) to reach an evidence-based product mechanism decision gate (Mechanism A vs. B vs. C) without premature app development.

---

## Stage 1 — Adoption Risk & Survival Modeling (`H1`, `EXP-001` to `EXP-004`)
1. **Build `src/aifurgood/models/adoption.py`:**
   - Implement 5-fold `StratifiedGroupKFold(group='RescuerID')` tabular LightGBM + Ordinal Logistic baselines (`EXP-001`).
   - Run mandatory **mutable-snapshot ablation** (with vs. without `Sterilized`, `Vaccinated`, `Dewormed`, `Fee`, `PhotoAmt`) to quantify snapshot leakage.
   - Add TF-IDF + TruncatedSVD + Google Sentiment features (`EXP-002`) and Vision metadata / compact image embeddings (`EXP-003`).
   - Log all runs under `research/experiment-result-schema.json`.
2. **External Survival Cross-Check (`EXP-004`):**
   - Pair chronological intake-outcome episodes across the `155,423` matched `animal_id`s in Austin Animal Center (`2013–2025`), handling repeat stays and competing outcomes, and verify directional risk factors against `EXP-001`.

## Stage 2 — Lightweight Vision Engagement & Cross-Dataset Audit (`H2`, `H3`, `EXP-005` to `EXP-007`)
1. **Pawpularity Vision Embeddings (`EXP-005`, `EXP-006`):**
   - Extract cached embeddings locally using frozen lightweight backbones (e.g., MobileNetV3 / ConvNeXt-Tiny) under 5-fold near-duplicate-grouped CV.
   - Enforce the **H2 kill gate**: abandon vision engagement scoring if OOF RMSE fails to beat `19.09` (`>= 1.5` improvement over constant `20.591`).
   - Re-test at Adoption-aligned resolution (`~400 px`) to measure domain shift (`EXP-006`).
2. **Leak-Free Cross-Dataset Evaluation (`EXP-007`):**
   - Train Pawpularity scorers strictly excluding the `2,101` Adoption-overlapping images (`dhash <= 4`).
   - Measure partial correlation and $\Delta\text{QWK}$ of $\hat{p}(x)$ on Adoption `AdoptionSpeed` controlling for `Age`, `Type`, `Breed1`, `PhotoAmt`, and `RescuerID`; audit the strictly held-out overlapping subset separately.

## Stage 3 — Causal Match Policy & Synthetic Allocation (`H4`, `H5`, `EXP-008` to `EXP-011`)
1. **Karlan & List (2007) Off-Policy Evaluation (`EXP-008`, `EXP-009`):**
   - Freeze an 80/20 donor-level split (`seed=42`).
   - Compare no-match/direct-grant, uniform `1:1`, `2:1`, `3:1`, propensity heuristic, and two-part/AIPW uplift policies using strictly pre-treatment RFM features (excluding political/racial census variables from targeting).
   - Require statistically significant held-out IPW/DR improvement over uniform `1:1` with bootstrap 95% CIs and test sensitivity to verification overhead and `0%`–`50%` displacement.
2. **Budget-Constrained Allocation & Integer Ledger Stress Test (`EXP-010`, `EXP-011`):**
   - Benchmark need-weighted integer-cent knapsack allocation vs. popularity-weighted allocation across `10` deterministic seeds (`EXP-010`).
   - Run `1,000`-request concurrent idempotent ledger tests proving `0` duplicate payouts and `0` cap overspend (`EXP-011`).

## Stage 4 — Local Runtime/Cost Benchmark & Mechanism Decision Gate (`H6`, `EXP-012`)
1. Measure end-to-end M2 inference latency (`p50`/`p95` ms), peak RSS MB, and **estimated** monthly cost per `1,000` MAU (`EXP-012`).
2. Review all experiment logs against falsification criteria and **competition compliance gate** (including verifying whether trained weights can be shipped or whether public demo assets must use synthetic/open fixtures).
3. Select the single primary product mechanism (A, B, or C) only after Stage 4 evidence review.
