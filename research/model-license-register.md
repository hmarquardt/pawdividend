# Model and Library License Audit Register (Phase 1)

**Purpose:** Ensure zero legal ambiguity or Kaggle data-license leakage before any future public release or live demo. No restricted competition dataset weights or images are bundled into public endpoints.

---

## 1. Model Artifact Inventory & Distribution Clearance

| Artifact / Model | Source Training Data | Code / Weight License | Distributable in Public Repo / Demo? | Phase 1 Role |
|---|---|---|---|---|
| **Austin Open Adoption Model** (`src/pawdividend/models/austin_open_adoption_model.json`) | Public Domain City of Austin Animal Center (`2013–2025`, `0` competition records) | **MIT / Public Domain** | **YES** (clean open-data coefficients + covariance matrix) | Primary transparent adoption-difficulty estimator in PawDividend UI (`observed` Austin transfer baseline; strictly excludes sterilization/medical care penalties). |
| **Rules-Based Missing-Attribute & Zero-Photo Fallback** (`src/pawdividend/intelligence.py`) | Domain-derived heuristics | **MIT** | **YES** | Automatic conservative fallback whenever species, age, or portrait is absent (`uncertainty_wide`, `human_review_required=True`). |
| **Open Image Quality & Framing Heuristic** (`src/pawdividend/intelligence.py`) | Zero external training data (deterministic Pillow resolution, sharpness, exposure, center-contrast stats) | **MIT** | **YES** | Interpretable baseline & fallback visual engagement estimator when ONNX backbone is omitted or disabled. |
| **Pretrained `MobileNetV3-Large` ONNX** (`artifacts/private/models/mobilenet_v3_large_emb.onnx`, `11.33 MB`) | ImageNet-1K (`torchvision.models.MobileNet_V3_Large_Weights.IMAGENET1K_V2`) | `torchvision` **BSD-3-Clause**; ImageNet-1K weights research/permissive use | **Conditionally YES (Verify weight card before commercial use)** — exported locally via ONNX Runtime CPU (`5.8 ms` p50) | Optional local visual embedding extractor inside Phase 1 desktop/server runtime without importing `torch`. Zero competition fine-tuning applied to weights. |
| **Phase 0B Competition-Trained Models** (`EXP-001`–`EXP-003` LightGBM, `EXP-005`–`EXP-007` Ridge heads) | PetFinder Adoption Prediction (`14,993` rows) & Pawpularity (`9,912` rows) | **Competition Non-Commercial Rules** (restricted redistribution) | **NO (Default Blocked until Kaggle rule review confirms weight release eligibility)** | Retained strictly in local Phase 0B benchmarks and Kaggle reproducibility notebook only. Never deployed in PawDividend web server! |

---

## 2. Research Models vs. Phase 1 Demonstration Models Comparison

| Dimension | Phase 0B Research Best (`EXP-003` / `EXP-005`) | Phase 1 Open Demonstration Model (`Austin Open LR + Open Visual`) | Why This Separation Protects the Project |
|---|---|---|---|
| **Training Corpus** | PetFinder Adoption (`n=14,993`) + Pawpularity (`n=9,912`) | Austin Animal Center Public Domain (`n=163,853` episodes) + heuristic visual quality + optional untuned ImageNet-1K ONNX | Eliminates risk of violating Kaggle noncommercial/non-redistribution rules if demo code is open-sourced under MIT. |
| **Predictive Target** | `AdoptionSpeed` ordinal (0–4) & Pawpularity `1–100` | `P(not adopted within 30 days)` (`AUROC` reported on unseen `2023–2025` Austin holdout) + interpretable visual appeal index | Explicit non-causal contextual cue rather than claiming exact Malaysian adoption durations or donor propensity. |
| **Confounded Care Protection** | Tested ablations excluding `Sterilized`/`Vaccinated`/`Fee` (`A1` vs `A3`) | `neutered_at_intake`, `sterilized`, `vaccinated`, `fee` completely **omitted from model features** | Prevents confounded shelter sterilization artifacts from downgrading responsible rescue pets. |

---

## 3. Core Runtime Libraries Audit

- **FastAPI (`MIT`), Starlette (`BSD-3`), Uvicorn (`BSD-3`), Pydantic (`MIT`), Jinja2 (`BSD-3`), Cryptography (`Apache-2.0 / BSD-3`), Pillow (`HPND` / MIT-like), NumPy (`BSD-3`), ONNX Runtime (`MIT`), LightGBM (`MIT`), scikit-learn (`BSD-3`), DuckDB (`MIT`), Playwright (`Apache-2.0`):** All OSI-approved permissive open-source licenses fully compatible with an `MIT` Phase 1 submission.
- **Zero External LLM Dependencies:** No OpenAI, Anthropic, Google Gemini API keys or remote inference calls are required or permitted for normal application operation.

## Phase 2B serving and redistribution gate

The tables above record historical research and fallback artifacts. The current runtime serves only documented welfare and portrait-quality rules. It imports neither LightGBM nor ONNX Runtime and loads no Austin model file. The historical Austin model and revised fits have no runtime performance claim. Keep both PetFinder derivative weights and ImageNet-derived ONNX outside the candidate pending written rights clearance and confirmation of the controlling Kaggle obligations.
