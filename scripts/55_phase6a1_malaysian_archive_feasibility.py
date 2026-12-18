#!/usr/bin/env python3
"""Phase 6A.1 — is the restricted PetFinder.my Adoption Prediction archive usable for an
interval-censored adoption-time model?

LOCAL-ONLY analysis. Reads restricted local data; writes only aggregate metrics (no IDs,
names, descriptions, row-level records) and saves NO model weights and NO restricted data.
No PetFinder.my endpoints are called.
"""
from __future__ import annotations

import json, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import brier_score_loss, cohen_kappa_score, log_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / "data" / "petfinder-adoption-prediction" / "train" / "train.csv"
SPLITS = ROOT / "artifacts" / "private" / "splits" / "adoption_splits.parquet"
OUT = ROOT / "artifacts" / "public" / "phase6a1_malaysian_archive_feasibility.json"

CAT_COLS = ["Type", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength",
            "Vaccinated", "Dewormed", "Sterilized", "Health", "State"]
NUM_COLS = ["Age", "Quantity", "Fee", "VideoAmt", "PhotoAmt"]


def main() -> int:
    t0 = time.time()
    if not TRAIN.exists() or not SPLITS.exists():
        print("Restricted local archive/splits missing; cannot run local feasibility analysis.")
        return 1
    df = pd.read_csv(TRAIN, low_memory=False)
    sp = pd.read_parquet(SPLITS)
    assert len(df) == len(sp) == 14993
    y = df["AdoptionSpeed"].to_numpy(dtype=int)
    is_hold = sp["is_holdout"].to_numpy(dtype=bool)
    X = pd.DataFrame(index=df.index)
    for c in CAT_COLS:
        X[c] = pd.to_numeric(df[c], errors="coerce").fillna(-1).astype(np.int32)
    for c in NUM_COLS:
        X[c] = pd.to_numeric(df[c], errors="coerce").fillna(-1).astype(np.float32)
    train_idx = np.where(~is_hold)[0]; hold_idx = np.where(is_hold)[0]
    # Verify grouped holdout does not share RescuerID with train (for reporting only)
    train_resc = set(df.loc[train_idx, "RescuerID"].astype(str)); hold_resc = set(df.loc[hold_idx, "RescuerID"].astype(str))
    model = LGBMClassifier(objective="multiclass", num_class=5, n_estimators=150, num_leaves=31, learning_rate=0.05,
                           min_child_samples=50, subsample=0.9, colsample_bytree=0.9, random_state=42, n_jobs=4, verbosity=-1)
    model.fit(X.iloc[train_idx], y[train_idx])
    proba = model.predict_proba(X.iloc[hold_idx])
    pred = model.classes_[np.argmax(proba, axis=1)]
    yh = y[hold_idx]
    base = pd.Series(y[train_idx]).value_counts(normalize=True).reindex(range(5)).fillna(0).to_numpy()
    # baseline ordinal expected value? use majority class for QWK baseline
    maj = int(np.argmax(base))
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "PHASE6A.1 Malaysian archive interval-censored feasibility (LOCAL RESTRICTED DATA)",
        "data_publication": "NONE — aggregate metrics only; no IDs, names, descriptions, row-level data or model weights saved",
        "local_only_restricted_data": True,
        "model_weights_saved": False,
        "n_listings": int(len(df)),
        "columns_available": [c for c in df.columns.tolist()],
        "has_dates_or_exact_times": False,
        "adoptionspeed_interval_definition": {
            "source": "competition documentation / research/reproducibility-and-governance.md",
            "0": "same day as listing", "1": "1-7 days", "2": "8-30 days", "3": "31-90 days",
            "4": ">100 days / no adoption (right-censored at 100 days; 91-100 day gap not separately defined)",
        },
        "counts_by_interval": {str(k): int(v) for k, v in pd.Series(y).value_counts().sort_index().items()},
        "group_holdout": {"train_n": int(len(train_idx)), "holdout_n": int(len(hold_idx)),
                            "rescuer_overlap_train_holdout": int(len(train_resc & hold_resc)),
                            "note": "RescuerID overlap=0 indicates grouped holdout; final model never used RescuerID as feature."},
        "features_used": CAT_COLS + NUM_COLS,
        "excluded_features": ["PetID", "RescuerID", "Name", "Description", "AdoptionSpeed"],
        "grouped_time_model": {"type": "5-class discrete interval hazard / multiclass model (LightGBM)", "evaluates_on_frozen_holdout_once": True, "hyperparameters": {"n_estimators": 150, "num_leaves": 31, "learning_rate": 0.05, "min_child_samples": 50, "seed": 42}},
        "holdout_metrics": {
            "n": int(len(hold_idx)),
            "qwk_argmax": round(float(cohen_kappa_score(yh, pred, weights="quadratic")), 4),
            "qwk_majority_baseline": round(float(cohen_kappa_score(yh, np.full_like(yh, maj), weights="quadratic")), 4),
            "class4_auroc": round(float(roc_auc_score((yh == 4).astype(int), proba[:, list(model.classes_).index(4)])), 4),
            "class4_brier": round(float(brier_score_loss((yh == 4).astype(int), proba[:, list(model.classes_).index(4)])), 4),
            "multiclass_logloss": round(float(log_loss(yh, proba, labels=[0, 1, 2, 3, 4])), 4),
            "mean_abs_interval_error": round(float(np.mean(np.abs(pred - yh))), 4),
        },
        "feasibility_conclusion": "PARTIAL — archive supports a grouped/interval-censored listing-outcome model (5 discrete intervals; class 4 right-censored >100d) using pre-outcome listing features without RescuerID; but it has no listing or outcome dates, exact times, competing outcomes (transfer/death/return), or pre-listing shelter time, so it cannot estimate continuous time-in-care or care runway. Restricted licence forbids redistribution of data or weights; not deployable in the public app; do not equate time from listing to adoption with total time in care.",
        "limitations": [
            "AdoptionSpeed=4 is right-censored at >100 days and group 3 ends at 90 days; no dates or exact durations.",
            "No competing-outcome categories beyond ordinal adoption windows; transfers/euthanasia are not separately observed.",
            "RescuerID cannot be used at inference (grouped holdout, no overlap) and listing-level data are restricted competition data.",
            "Distinct interval boundaries and group definitions come from competition documentation; not a clinical/welfare outcome.",
            "No Malaysian public historical animal-level shelter intake/outcome dataset was located; this archive is restricted and listing-level only.",
        ],
        "runtime_seconds": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", OUT, "| holdout metrics:", report["holdout_metrics"], "| runtime", report["runtime_seconds"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
