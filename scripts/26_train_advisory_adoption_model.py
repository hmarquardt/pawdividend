"""Train and export the PawDividend advisory Austin 30-day comparator artifact.

Fits only on public-domain City of Austin development cohorts (intakes with a complete
30-day window before 2020-01-01) and the 2020 calibration cohort. The frozen 2021-2022
evaluation cohort and the untouched 2023-2025 holdout are never used for fitting or for
hyperparameter selection; hyperparameters are copied unchanged from protocol revision 2.

Output: src/pawdividend/models/austin_advisory_adoption_30d.json (public-domain derived).
"""

from __future__ import annotations

import importlib.util
import json

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression

from aifurgood.config import EXTERNAL_DATA_DIR, GLOBAL_SEED, PROJECT_ROOT
from pawdividend.config import AUSTIN_ADVISORY_MODEL_PATH
from aifurgood.governance import sha256_file, utc_now_iso
from pawdividend.advisory import ADVISORY_SCHEMA, FEATURE_ORDER, _sigmoid, _tree_leaf

PROTOCOL_SCRIPT = PROJECT_ROOT / "scripts" / "21_revalidate_austin.py"
PROTOCOL_DOC = PROJECT_ROOT / "research" / "phase-2b-austin-protocol.md"


def _load_protocol():
    spec = importlib.util.spec_from_file_location("austin_protocol_p2c", PROTOCOL_SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def train() -> dict:
    """Fit the frozen-protocol model on development cohorts only and verify scorer parity."""
    study = _load_protocol()
    source = EXTERNAL_DATA_DIR / "austin_animal_center"
    intake_file, outcome_file = (
        source / f"aac_{part}_2013_2025.csv" for part in ("intakes", "outcomes")
    )
    intakes, outcomes = (pd.read_csv(path, low_memory=False) for path in (intake_file, outcome_file))

    frame = study.episodes(intakes, outcomes)
    frame = frame[frame["animal_type"].isin(["Cat", "Dog"])]
    fit = frame[frame["known"] & (frame["deadline"] < study.CAL_START)]
    calibrate = frame[frame["known"] & (frame["event_time"] >= study.CAL_START)
                      & (frame["deadline"] < study.FINAL_START)]
    assert fit["event_time"].max() < study.CAL_START
    assert calibrate["event_time"].max() < study.FINAL_START
    assert fit["deadline"].max() < study.CAL_START
    assert calibrate["deadline"].max() < study.FINAL_START

    x_fit, x_cal = study.features(fit), study.features(calibrate)
    assert list(x_fit.columns) == list(FEATURE_ORDER), "feature map changed"
    model = LGBMClassifier(
        n_estimators=60, num_leaves=9, learning_rate=0.06, min_child_samples=150,
        random_state=GLOBAL_SEED, n_jobs=2, verbosity=-1, deterministic=True, force_col_wise=True,
    ).fit(x_fit, fit["label"])
    raw_cal = model.predict(x_cal, raw_score=True)
    calibration = LogisticRegression(C=100, random_state=GLOBAL_SEED).fit(
        raw_cal.reshape(-1, 1), calibrate["label"]
    )

    dump = model.booster_.dump_model()
    trees = [{"tree_index": int(item["tree_index"]), "tree_structure": item["tree_structure"]}
             for item in dump["tree_info"]]

    sample = x_cal.iloc[:2500].to_numpy(dtype=float)
    reference = model.predict(x_cal.iloc[:2500], raw_score=True)
    pure = [sum(_tree_leaf(tree["tree_structure"], list(row)) for tree in trees) for row in sample]
    max_diff = float(np.max(np.abs(np.asarray(pure) - np.asarray(reference))))

    probabilities = np.array([
        _sigmoid(float(calibration.intercept_[0]) + float(calibration.coef_[0][0]) * value)
        for value in raw_cal
    ])
    lower_below = float(np.quantile(probabilities, 0.25))
    higher_at_or_above = float(np.quantile(probabilities, 0.75))
    return {
        "artifact": None, "trees": trees, "calibration": calibration, "max_diff": max_diff,
        "fit": fit, "calibrate": calibrate, "lower_below": lower_below,
        "higher_at_or_above": higher_at_or_above, "probabilities": probabilities,
        "intake_file": intake_file, "outcome_file": outcome_file,
    }


def build_artifact(bundle: dict) -> dict:
    calibration = bundle["calibration"]
    fit, calibrate = bundle["fit"], bundle["calibrate"]
    return {
        "schema": ADVISORY_SCHEMA,
        "artifact_id": "austin-advisory-30d-2026-12-17",
        "created_utc": utc_now_iso(),
        "model_family": (
            "LightGBM binary gradient-boosted trees (60 trees, 9 leaves) plus Platt logistic "
            "calibration; exported as plain JSON and scored in pure Python"
        ),
        "objective": "no recorded adoption at the City of Austin Animal Center within 30 days of intake",
        "label_definition": (
            "label=1 when no adoption is recorded inside the 30-day window, including adoption after "
            "day 30, still in shelter at day 30, and early competing exits (transfer, return to owner, "
            "euthanasia, death). Episodes with insufficient follow-up or ambiguous exits are excluded."
        ),
        "population": (
            "Dogs and cats with a complete 30-day window at Austin Animal Center: fit on intakes "
            "before 2020-01-01, Platt calibration on 2020 intakes. US municipal shelter only."
        ),
        "horizon_days": 30,
        "feature_order": list(FEATURE_ORDER),
        "missing_value_handling": (
            "Features carry explicit missing indicators (age_missing, breed_missing, "
            "intake_type_missing); the runtime abstains when species or age is absent."
        ),
        "trees": bundle["trees"],
        "calibration": {
            "method": "platt_logistic_regression",
            "coef": float(calibration.coef_[0][0]),
            "intercept": float(calibration.intercept_[0]),
        },
        "bands": {
            "lower_below": round(bundle["lower_below"], 6),
            "higher_at_or_above": round(bundle["higher_at_or_above"], 6),
            "reference_distribution": "calibration-cohort (2020 intake) predicted probabilities, 25th/75th percentiles",
        },
        "provenance": {
            "protocol_doc_sha256": sha256_file(PROTOCOL_DOC),
            "protocol_script_sha256": sha256_file(PROTOCOL_SCRIPT),
            "source_sha256": {
                "intakes": sha256_file(bundle["intake_file"]),
                "outcomes": sha256_file(bundle["outcome_file"]),
            },
            "fit_rows": int(len(fit)),
            "calibration_rows": int(len(calibrate)),
            "fit_label_prevalence": round(float(fit["label"].mean()), 6),
            "calibration_label_prevalence": round(float(calibrate["label"].mean()), 6),
            "seed": GLOBAL_SEED,
            "hyperparameters_frozen_in_protocol": (
                "n_estimators=60, num_leaves=9, learning_rate=0.06, min_child_samples=150, seed=42"
            ),
            "evaluation_cohorts_used_for_fitting": False,
            "holdout_2023_2025_used": False,
            "source_license": "City of Austin open data, public domain (research/external-data-register.md)",
            "petfinder_weights_used": False,
        },
        "scorer_parity": {
            "rows_checked": 2500,
            "max_abs_difference_vs_lightgbm_raw_score": bundle["max_diff"],
        },
        "limitations": [
            "One US municipal shelter; not a Malaysian, shelter-wide or rescue-population estimate.",
            "Advisory only: it never approves, denies or re-ranks a funding need.",
            "Competing exits (transfer, return to owner, euthanasia) sit inside the negative label.",
            "2021-2022 evaluation years were visible to earlier development fits; no prospective external test exists.",
            "Calibration reflects the 2020 Austin cohort only.",
        ],
        "not_for": [
            "eligibility or approval decisions",
            "funding, matching or reversion allocation",
            "any Malaysian, shelter or rescue population estimate",
            "individual animal welfare judgements",
        ],
        "license": {
            "artifact": "Original export under the repository MIT license; source data public domain",
            "redistribution": "Permitted (public-domain source, no competition data).",
        },
    }


def main() -> None:
    bundle = train()
    if bundle["max_diff"] > 1e-6:
        raise SystemExit(f"pure-Python scorer mismatch: {bundle['max_diff']}")
    artifact = build_artifact(bundle)
    AUSTIN_ADVISORY_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUSTIN_ADVISORY_MODEL_PATH.write_text(json.dumps(artifact, indent=1) + "\n", encoding="utf-8")
    probabilities = bundle["probabilities"]
    print(
        f"wrote {AUSTIN_ADVISORY_MODEL_PATH} ({AUSTIN_ADVISORY_MODEL_PATH.stat().st_size} bytes) "
        f"trees={len(bundle['trees'])} parity_max_diff={bundle['max_diff']:.2e}"
    )
    print(
        f"fit_rows={len(bundle['fit'])} calibration_rows={len(bundle['calibrate'])} "
        f"lower_below={bundle['lower_below']:.4f} higher_at_or_above={bundle['higher_at_or_above']:.4f} "
        f"probability_mean={probabilities.mean():.4f} observed={bundle['calibrate']['label'].mean():.4f}"
    )


if __name__ == "__main__":
    main()
