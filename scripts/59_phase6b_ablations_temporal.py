#!/usr/bin/env python3
"""Phase 6B — missingness-as-identifier, reduced common-feature model, missing-input
robustness and temporal-alignment checks for the care-runway release candidate."""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

ms = _load("ms", ROOT / "scripts" / "54_phase6a1_multi_shelter_validation.py")
rc = _load("rc", ROOT / "scripts" / "58_phase6b_release_candidate.py")

IN = ROOT / "data" / "derived" / "phase6a1_harmonized_episodes.parquet"
ART = ROOT / "artifacts" / "public" / "phase6b_ablation_and_temporal.json"
MODEL_OUT = ROOT / "src" / "pawdividend" / "models" / "care_runway_release_v1.json"
PHASE6A1 = ROOT / "artifacts" / "public" / "phase6a1_multi_shelter_validation.json"

RELEASE_SHELTERS = ("austin", "long_beach", "louisville")
EXTERNAL_SHELTERS = ("sonoma", "dallas")
ALL_SHELTERS = ("austin", "sonoma", "long_beach", "louisville", "dallas")
EVAL_START = {"austin": "2021-01-01", "sonoma": "2023-01-01", "long_beach": "2024-01-01",
              "louisville": "2025-01-01", "dallas": "2024-01-01"}

REDUCED_FEATURES = ("cat", "neutered", "neutered_missing", "it_stray", "it_owner", "it_other", "week")


def reduced_design(df: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["cat"] = (df["animal_type"] == "Cat").astype(np.float32)
    neu = pd.to_numeric(df["neutered_at_intake"], errors="coerce")
    out["neutered"] = neu.fillna(0).astype(np.float32)
    out["neutered_missing"] = neu.isna().astype(np.float32)
    itype = df["intake_type_h"].fillna("Unknown")
    out["it_stray"] = (itype == "Stray").astype(np.float32)
    out["it_owner"] = (itype == "Owner_Surrender").astype(np.float32)
    out["it_other"] = (itype == "Other").astype(np.float32)
    return out


def build_reduced_arrays(df: pd.DataFrame):
    df = ms.prep_times(df)
    F = reduced_design(df).to_numpy(dtype=np.float32)
    counts = df["last_week"].to_numpy(dtype=int) + 1
    idx = np.repeat(np.arange(len(df)), counts)
    starts = np.repeat(np.cumsum(counts) - counts, counts)
    week = (np.arange(len(idx)) - starts).astype(np.float32)
    X = np.empty((len(idx), F.shape[1] + 1), dtype=np.float32)
    X[:, :-1] = F[idx]
    X[:, -1] = week
    ev = df["event_code"].to_numpy(dtype=int)
    ew = df["event_week"].to_numpy(dtype=int)
    ev_rep = np.repeat(ev, counts)
    ew_rep = np.repeat(ew, counts)
    y = np.zeros(len(idx), dtype=np.int8)
    hit = (ev_rep > 0) & (week == ew_rep)
    y[hit] = ev_rep[hit]
    n_shelter = df["shelter"].value_counts().to_dict()
    weights = df["shelter"].map(lambda s: 1.0 / n_shelter[s]).to_numpy(dtype=float)
    weights = weights / weights.mean()
    sample_weight = np.repeat(weights, counts).astype(np.float32)
    return X, y, sample_weight


def predict_reduced_weeks(model, df: pd.DataFrame) -> np.ndarray:
    F = reduced_design(df).to_numpy(dtype=np.float32)
    n = len(df)
    probs = np.zeros((n, ms.H, 5), dtype=float)
    for k in range(ms.H):
        Xk = np.empty((n, F.shape[1] + 1), dtype=np.float32)
        Xk[:, :-1] = F
        Xk[:, -1] = k
        probs[:, k, :] = model.predict_proba(Xk)
    return probs


def missingness_summary(frame: pd.DataFrame) -> dict:
    out = {}
    for shelter in RELEASE_SHELTERS:
        sub = frame[frame["shelter"] == shelter]
        age_missing = sub["age_months"].isna()
        mixed_missing = sub["is_mixed_breed"].isna()
        neutered_missing = sub["neutered_at_intake"].isna()
        cond_unknown = sub["intake_condition_h"].fillna("Unknown") == "Unknown"
        itype_unknown = sub["intake_type_h"].fillna("Unknown") == "Unknown"
        out[shelter] = {
            "episodes": int(len(sub)),
            "age_missing_rate": round(float(age_missing.mean()), 4),
            "mixed_missing_rate": round(float(mixed_missing.mean()), 4),
            "neutered_missing_rate": round(float(neutered_missing.mean()), 4),
            "condition_unknown_rate": round(float(cond_unknown.mean()), 4),
            "intake_type_unknown_rate": round(float(itype_unknown.mean()), 4),
        }
    return out


def shelter_identity_check(frame: pd.DataFrame) -> dict:
    """Can missingness patterns alone identify the shelter? Rule + logistic classifier."""
    sig = pd.DataFrame({
        "age_missing": frame["age_months"].isna().astype(int),
        "mixed_missing": frame["is_mixed_breed"].isna().astype(int),
        "neutered_missing": frame["neutered_at_intake"].isna().astype(int),
        "condition_unknown": (frame["intake_condition_h"].fillna("Unknown") == "Unknown").astype(int),
        "intake_type_unknown": (frame["intake_type_h"].fillna("Unknown") == "Unknown").astype(int),
    })
    shelters = frame["shelter"].to_numpy()
    rule_pred = np.where(sig["mixed_missing"].to_numpy() == 1, "long_beach",
                         np.where(sig["age_missing"].to_numpy() == 1, "louisville", "austin"))
    rule_acc = float((rule_pred == shelters).mean())
    model = LogisticRegression(max_iter=300, random_state=42)
    model.fit(sig.to_numpy(), shelters)
    lr_pred = model.predict(sig.to_numpy())
    combos = sig.astype(str).agg("|".join, axis=1)
    combo_counts = combos.value_counts()
    top_combo, top_count = combo_counts.index[0], int(combo_counts.iloc[0])
    return {
        "rule": "mixed_missing -> long_beach; else age_missing -> louisville; else austin",
        "rule_accuracy": round(rule_acc, 4),
        "rule_by_shelter": {
            s: round(float((rule_pred[frame['shelter'].to_numpy() == s] == s).mean()), 4)
            for s in RELEASE_SHELTERS
        },
        "logistic_regression_accuracy": round(float(accuracy_score(shelters, lr_pred)), 4),
        "distinct_missingness_signatures": int(combo_counts.size),
        "most_common_signature": top_combo,
        "most_common_signature_share": round(float(top_count / len(frame)), 4),
        "note": (
            "Missingness indicators are not missing at random across the release training "
            "shelters; the model can partly infer shelter identity from them. Evaluated further "
            "with a reduced common-feature model and forced-missing scenarios."),
    }


def scenario_frame(frame: pd.DataFrame, scenario: str) -> pd.DataFrame:
    out = frame.copy()
    if scenario in {"age_missing_forced", "all_optional_unknown"}:
        out["age_months"] = np.nan
    if scenario in {"mixed_missing_forced", "all_optional_unknown"}:
        out["is_mixed_breed"] = np.nan
    if scenario in {"neutered_missing_forced", "all_optional_unknown"}:
        out["neutered_at_intake"] = np.nan
    if scenario in {"condition_unknown_forced", "all_optional_unknown"}:
        out["intake_condition_h"] = "Unknown"
    if scenario in {"intake_type_unknown_forced", "all_optional_unknown"}:
        out["intake_type_h"] = "Unknown"
    return out


def key_metrics(result: dict) -> dict:
    return {
        "adoption_brier_84": result["adoption"]["day_84"]["brier"],
        "adoption_auroc_84": result["adoption"]["day_84"]["auroc"],
        "adoption_mean_pred_84": result["adoption"]["day_84"]["mean_pred"],
        "adoption_observed_84": result["adoption"]["day_84"]["observed"],
        "duration_mae_days": result["care_duration_days"]["mean_abs_error"],
        "duration_bias_days": result["care_duration_days"]["bias_pred_minus_obs"],
        "central_80_interval_coverage": result["quantile_coverage"]["central_80_interval_q10_q90"],
        "target_80_coverage": result["quantile_coverage"]["target_80_at_or_below_q80"],
        "shortfall_rate": result["target_80"]["shortfall_rate"],
        "mean_excess_requested_days": result["target_80"]["mean_excess_requested_days"],
        "pinball_loss_q80": result["target_80"]["pinball_loss_q80"],
    }


def macro_metrics(per_shelter: dict) -> dict:
    rows = [entry["metrics"] if "metrics" in entry else entry for entry in per_shelter.values()]
    out = {}
    for key in rows[0]:
        values = [r[key] for r in rows if r.get(key) is not None]
        out[key] = round(float(np.mean(values)), 4) if values else None
    return out


def main() -> int:
    t0 = time.time()
    df = pd.read_parquet(IN)
    fit_all = df[df["period"] == "fit"].copy()
    eval_all = df[df["period"] == "eval"].copy()
    release_fit = fit_all[fit_all["shelter"].isin(RELEASE_SHELTERS)].copy()
    print(f"[abl] loaded {len(df)} episodes ({time.time() - t0:.1f}s)", flush=True)

    # 1. Missingness as an unintended shelter identifier
    missingness = {
        "missingness_rates": missingness_summary(release_fit),
        "shelter_identity_check": shelter_identity_check(release_fit),
    }
    print(f"[abl] missingness identity rule accuracy={missingness['shelter_identity_check']['rule_accuracy']}", flush=True)

    from pawdividend.care_runway import CareRunwayPlanner
    planner = CareRunwayPlanner(MODEL_OUT)
    assert planner.available, planner._error

    def plan_summary(**overrides) -> dict:
        base = dict(species="Dog", age_months=24.0, is_mixed_breed=True, is_neutered=True,
                    intake_type="Stray", intake_condition="Normal")
        base.update(overrides)
        res = planner.score(**base, daily_cost_cents=2500, currency="MYR", scenario="typical")
        return {"adoption_84": res["adoption_by_day"]["day_84"], "expected_days": res["expected_days"],
                "p80_days": res["p80_days"], "p90_days": res["p90_days"],
                "suggested_target_cents": res["suggested_target_cents"]}

    base_plan = plan_summary()
    sensitivity_scenarios = {
        "age_missing": plan_summary(age_months=None),
        "mixed_missing": plan_summary(is_mixed_breed=None),
        "neutered_missing": plan_summary(is_neutered=None),
        "condition_unknown": plan_summary(intake_condition=None),
        "intake_type_unknown": plan_summary(intake_type=None),
        "all_optional_unknown": plan_summary(age_months=None, is_mixed_breed=None, is_neutered=None,
                                             intake_type=None, intake_condition=None),
    }
    for name, scenario in sensitivity_scenarios.items():
        scenario["adoption_84_delta_pp"] = round((scenario["adoption_84"] - base_plan["adoption_84"]) * 100, 2)
        scenario["expected_days_delta"] = round(scenario["expected_days"] - base_plan["expected_days"], 2)
    missingness["model_sensitivity_to_missingness"] = {
        "base_profile": {"species": "Dog", "age_months": 24.0, "is_mixed_breed": True,
                         "is_neutered": True, "intake_type": "Stray", "intake_condition": "Normal",
                         "daily_cost_cents": 2500, "currency": "MYR", **base_plan},
        "scenarios": sensitivity_scenarios,
        "note": "Flipping a populated input to missing changes the estimate because missingness is modelled; it is a proxy for shelter mix, not a causal effect.",
    }

    # 2. Reduced common-feature model (features present in all three release shelters)
    Xr, yr, swr = build_reduced_arrays(release_fit)
    reduced_model = ms.fit_model(Xr, yr, swr)
    del Xr, yr
    reduced_internal = {}
    for s in RELEASE_SHELTERS:
        ev = eval_all[eval_all["shelter"] == s].copy()
        cif, S = ms.cif_from_probs_vec(predict_reduced_weeks(reduced_model, ev))
        reduced_internal[s] = {"n_eval": int(len(ev)), "metrics": key_metrics(rc.evaluate_planning(ev, cif, S))}
    reduced_external = {}
    for s in EXTERNAL_SHELTERS:
        ev = eval_all[eval_all["shelter"] == s].copy()
        cif, S = ms.cif_from_probs_vec(predict_reduced_weeks(reduced_model, ev))
        reduced_external[s] = {"n_eval": int(len(ev)), "metrics": key_metrics(rc.evaluate_planning(ev, cif, S))}
    reduced = {
        "features": list(REDUCED_FEATURES),
        "why": "Species, neutered status, intake type and week are populated for Austin, Long Beach and Louisville; age, breed/mixed and condition are not common to all three.",
        "internal_chronological": reduced_internal,
        "external_evaluation": reduced_external,
        "internal_macro": macro_metrics(reduced_internal),
        "external_macro": macro_metrics(reduced_external),
    }
    print(f"[abl] reduced model internal macro={reduced['internal_macro']} ({time.time() - t0:.1f}s)", flush=True)

    # 3. Missing-input robustness of the full release candidate (LightGBM scoring)
    release_model, _ = rc.train_from_episodes(release_fit)
    robustness = {}
    for scenario in ("observed_inputs", "age_missing_forced", "mixed_missing_forced",
                     "neutered_missing_forced", "condition_unknown_forced",
                     "intake_type_unknown_forced", "all_optional_unknown"):
        frame = scenario_frame(eval_all, scenario)
        cif, S = ms.cif_from_probs_vec(ms.predict_probs_weeks(release_model, frame, include_site=False))
        robustness[scenario] = key_metrics(rc.evaluate_planning(frame, cif, S))
        print(f"[abl] robustness {scenario}: adoption84 brier={robustness[scenario]['adoption_brier_84']} auroc={robustness[scenario]['adoption_auroc_84']} MAE={robustness[scenario]['duration_mae_days']} ({time.time() - t0:.1f}s)", flush=True)

    # 4. Temporal alignment check of leave-one-shelter-out experiments
    phase6a1 = json.loads(PHASE6A1.read_text()) if PHASE6A1.exists() else {}
    published_loso = (phase6a1.get("macro_summary", {}).get("loso", {}).get("pooled_loso", {}))
    loso = {}
    for held in ALL_SHELTERS:
        cutoff = pd.Timestamp(EVAL_START[held], tz="UTC") - pd.Timedelta(days=84)
        other = fit_all[fit_all["shelter"] != held]
        after_share = float((other["intake_date"] > cutoff).mean())
        per_source = {}
        for source in ALL_SHELTERS:
            if source == held:
                continue
            sub = other[other["shelter"] == source]
            per_source[source] = {
                "episodes": int(len(sub)),
                "max_intake_date": str(sub["intake_date"].max()) if len(sub) else None,
                "share_after_cutoff": round(float((sub["intake_date"] > cutoff).mean()), 4) if len(sub) else None,
            }
        aligned_fit = other[other["intake_date"] <= cutoff].copy()
        ev = eval_all[eval_all["shelter"] == held].copy()
        results = {}
        for name, frame in (("misaligned_loso_fit_periods", other),
                            ("temporally_aligned_loso", aligned_fit)):
            if len(frame) < 1000:
                results[name] = {"unavailable": "insufficient temporally aligned episodes",
                                 "n_train_episodes": int(len(frame))}
                continue
            model, rows = rc.train_from_episodes(frame)
            cif, S = ms.cif_from_probs_vec(ms.predict_probs_weeks(model, ev, include_site=False))
            metrics = key_metrics(rc.evaluate_planning(ev, cif, S))
            metrics["n_train_episodes"] = int(rows)
            results[name] = metrics
            del model
        loso[held] = {
            "n_eval": int(len(ev)),
            "eval_window_start": EVAL_START[held],
            "alignment_cutoff_utc": str(cutoff.date()),
            "other_shelter_fit_episodes": int(len(other)),
            "share_other_shelter_fit_episodes_after_cutoff": round(after_share, 4),
            "temporally_aligned_train_episodes": int(len(aligned_fit)),
            "per_source": per_source,
            "models": results,
            "phase6a1_published_misaligned_loso_reference": published_loso,
        }
        print(f"[abl] LOSO {held}: share_after_cutoff={after_share:.3f} misaligned={results.get('misaligned_loso_fit_periods', {}).get('adoption_auroc_84')} aligned={results.get('temporally_aligned_loso', {}).get('adoption_auroc_84')} ({time.time() - t0:.1f}s)", flush=True)

    loso_macro = {}
    for name in ("misaligned_loso_fit_periods", "temporally_aligned_loso"):
        rows = [v["models"][name] for v in loso.values() if name in v["models"] and "adoption_auroc_84" in v["models"][name]]
        if rows:
            loso_macro[name] = {
                key: round(float(np.mean([row[key] for row in rows])), 4)
                for key in rows[0] if key != "n_train_episodes"
            }
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "PHASE6B ablations, missing-input robustness and LOSO temporal alignment",
        "missingness_as_shelter_identifier": missingness,
        "reduced_common_feature_model": reduced,
        "missing_input_robustness_pooled_all_eval_cohorts": robustness,
        "leave_one_shelter_out_temporal_alignment": loso,
        "loso_macro": loso_macro,
        "disclosure": (
            "Phase 6A.1 leave-one-shelter-out training used other shelters' fit-period "
            "episodes that in several folds include years later than the held-out evaluation "
            "window; those experiments must not be portrayed as prospective historical "
            "forecasting. The temporally aligned variant restricts training to episodes "
            "whose 84-day outcome window ended before the held-out evaluation start."),
        "runtime_seconds": round(time.time() - t0, 1),
    }
    ART.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print("[abl] wrote", ART, "runtime", report["runtime_seconds"], "s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
