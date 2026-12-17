"""Open-license adoption-difficulty model trained solely on Public Domain Austin Animal Center data."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score

from aifurgood.austin_validation import _construct_episodes
from aifurgood.config import ARTIFACTS_PUBLIC_DIR, EXTERNAL_DATA_DIR, GLOBAL_SEED
from aifurgood.governance import get_process_peak_rss_mb, save_json, sha256_file, utc_now_iso
from pawdividend.config import AUSTIN_OPEN_MODEL_PATH

OPEN_FEATURE_NAMES: list[str] = [
    "is_dog",
    "age_0_3m",
    "age_4_12m",
    "age_13_36m",
    "age_37_84m",
    "age_gt_84m",
    "is_mixed_breed",
    "is_stray_intake",
]


def _featurize_austin_open(df: pd.DataFrame) -> np.ndarray:
    """Build strictly pre-care intake features (never uses neutered/sterilized status)."""
    age = df["age_months"].fillna(-1.0).to_numpy(dtype=np.float64)
    is_dog = (df["animal_type"] == "Dog").to_numpy(dtype=np.float64)
    age_0_3m = ((age >= 0.0) & (age <= 3.0)).astype(np.float64)
    age_4_12m = ((age > 3.0) & (age <= 12.0)).astype(np.float64)
    age_13_36m = ((age > 12.0) & (age <= 36.0)).astype(np.float64)
    age_37_84m = ((age > 36.0) & (age <= 84.0)).astype(np.float64)
    age_gt_84m = (age > 84.0).astype(np.float64)
    is_mixed = df["breed"].str.contains("Mix|/", case=False, na=False).to_numpy(dtype=np.float64)
    is_stray = (df["intake_type"] == "Stray").to_numpy(dtype=np.float64)
    return np.column_stack(
        [
            is_dog,
            age_0_3m,
            age_4_12m,
            age_13_36m,
            age_37_84m,
            age_gt_84m,
            is_mixed,
            is_stray,
        ]
    )


def train_and_export_open_austin_model() -> dict[str, Any]:
    """Train calibrated 30-day non-adoption logistic model exclusively on Public Domain Austin data."""
    in_path = EXTERNAL_DATA_DIR / "austin_animal_center" / "aac_intakes_2013_2025.csv"
    out_path = EXTERNAL_DATA_DIR / "austin_animal_center" / "aac_outcomes_2013_2025.csv"
    in_df = pd.read_csv(in_path, low_memory=False)
    out_df = pd.read_csv(out_path, low_memory=False)

    ep_df, _ = _construct_episodes(in_df, out_df)
    dc = ep_df[
        ep_df["animal_type"].isin(["Dog", "Cat"])
        & ep_df["episode_status"].isin(["closed_paired", "right_censored_at_cutoff"])
    ].copy()

    # Target: NOT adopted within 30 days (excludes fast Transfer/RTO confusion by tracking prolonged non-adoption)
    dc["not_adopted_30d"] = (
        ~((dc["competing_event"] == "Adoption") & (dc["los_days"] <= 30.0))
    ).astype(int)

    train_df = dc[dc["intake_year"] <= 2022].reset_index(drop=True)
    test_df = dc[dc["intake_year"] >= 2023].reset_index(drop=True)

    X_train = _featurize_austin_open(train_df)
    y_train = train_df["not_adopted_30d"].to_numpy(dtype=np.int64)
    X_test = _featurize_austin_open(test_df)
    y_test = test_df["not_adopted_30d"].to_numpy(dtype=np.int64)

    clf = LogisticRegression(C=1.0, max_iter=500, random_state=GLOBAL_SEED)
    clf.fit(X_train, y_train)

    p_train = clf.predict_proba(X_train)[:, 1]
    p_test = clf.predict_proba(X_test)[:, 1]

    # Asymptotic covariance matrix of logistic regression weights for inference CI intervals
    X_design = np.column_stack([np.ones(len(X_train)), X_train])
    weights = p_train * (1.0 - p_train)
    fisher_info = (X_design.T * weights) @ X_design + np.eye(X_design.shape[1]) * 1e-4
    cov_matrix = np.linalg.inv(fisher_info)

    model_artifact: dict[str, Any] = {
        "model_id": "pawdividend_austin_open_lr_v1",
        "license": "MIT code; trained exclusively on Public Domain City of Austin Open Data (0 competition records)",
        "created_utc": utc_now_iso(),
        "source_intakes_sha256": sha256_file(in_path),
        "source_outcomes_sha256": sha256_file(out_path),
        "target_definition": "1 - P(adopted within 30 days) on non-medical intake attributes",
        "excluded_confounded_features": [
            "neutered_at_intake",
            "sterilized",
            "vaccinated",
            "dewormed",
            "medical_care_spending",
            "fee",
        ],
        "feature_names": OPEN_FEATURE_NAMES,
        "intercept": float(clf.intercept_[0]),
        "coefficients": [float(c) for c in clf.coef_[0]],
        "logit_cov_matrix": [[float(v) for v in row] for row in cov_matrix],
        "train_n": int(len(train_df)),
        "test_n": int(len(test_df)),
        "train_base_rate": round(float(np.mean(y_train)), 4),
        "test_base_rate": round(float(np.mean(y_test)), 4),
        "test_2023_2025_auroc": round(float(roc_auc_score(y_test, p_test)), 4),
        "test_2023_2025_brier": round(float(brier_score_loss(y_test, p_test)), 4),
    }

    AUSTIN_OPEN_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    save_json(AUSTIN_OPEN_MODEL_PATH, model_artifact)

    summary = {
        **{k: v for k, v in model_artifact.items() if k != "logit_cov_matrix"},
        "artifact_path": str(AUSTIN_OPEN_MODEL_PATH.relative_to(AUSTIN_OPEN_MODEL_PATH.parents[3])),
        "artifact_bytes": AUSTIN_OPEN_MODEL_PATH.stat().st_size,
        "peak_rss_mb": get_process_peak_rss_mb(),
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "phase1_open_fallback_model.json", summary)
    return summary
