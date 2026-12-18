#!/usr/bin/env python3
"""Phase 6B — train, export and validate the multi-shelter Care Runway release candidate.

Training sources: Austin (public domain), Long Beach (CC BY 4.0), Louisville (PDDL) ONLY.
External evaluation domains (not used for training; previously examined in Phase 6A.1 —
not prospectively untouched holdouts): Sonoma County and Dallas. No PetFinder.my data,
no paid APIs. Exports a compact pure-Python scoring artifact.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
_spec = importlib.util.spec_from_file_location(
    "ms", ROOT / "scripts" / "54_phase6a1_multi_shelter_validation.py")
ms = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ms)

IN = ROOT / "data" / "derived" / "phase6a1_harmonized_episodes.parquet"
ART = ROOT / "artifacts" / "public" / "phase6b_release_candidate.json"
MODEL_OUT = ROOT / "src" / "pawdividend" / "models" / "care_runway_release_v1.json"

RELEASE_SHELTERS = ("austin", "long_beach", "louisville")
EXTERNAL_SHELTERS = ("sonoma", "dallas")
ALL_SHELTERS = ("austin", "sonoma", "long_beach", "louisville", "dallas")
EVAL_START = {
    "austin": "2021-01-01", "sonoma": "2023-01-01", "long_beach": "2024-01-01",
    "louisville": "2025-01-01", "dallas": "2024-01-01",
}
CLASS_NAMES = (
    "no_event", "adoption", "transfer_other", "return_to_owner", "euthanasia_died",
)

TRAINING_LICENCES = {
    "austin": "City of Austin Open Data — public domain",
    "long_beach": "City of Long Beach Animal Care Services — CC BY 4.0 (attribution)",
    "louisville": "Louisville Metro Animal Services — PDDL",
}


def pinball(obs: np.ndarray, pred: np.ndarray, tau: float) -> float:
    delta = obs - pred
    return float(np.mean(np.maximum(tau * delta, (tau - 1.0) * delta)))


def qbounds(cif: np.ndarray, q: float) -> tuple[np.ndarray, np.ndarray]:
    cumulative = cif[:, :, 1:].sum(axis=2)
    reached = cumulative >= q
    idx = np.argmax(reached, axis=1)
    none = ~reached.any(axis=1)
    lo = np.where(none, 0.0, 7.0 * idx)
    hi = np.where(none, 84.0, 7.0 * (idx + 1))
    return lo, hi


def evaluate_planning(eval_df: pd.DataFrame, cif: np.ndarray, survival: np.ndarray) -> dict:
    """Product-facing metrics: adoption Brier/AUROC, duration error, quantile loss,
    central-interval coverage, target coverage/shortfall/excess and species subgroups."""
    ev = eval_df["event"].map(ms.EVENT_TO_CODE).fillna(0).astype(int).to_numpy()
    los = eval_df["los_days"].to_numpy(dtype=float)
    obs = np.minimum(los, 84.0)
    out: dict = {"n": int(len(eval_df)), "adoption": {}}
    for h in (4, 8, 12):
        y = ((ev == 1) & (los < 7 * h)).astype(int)
        out["adoption"][f"day_{7 * h}"] = ms.metric_pair(y, cif[:, h - 1, 1])
    y_other = (((ev >= 2) & (ev <= 4)) & (los < 84)).astype(int)
    out["other_exit_84"] = ms.metric_pair(y_other, cif[:, 11, 2:5].sum(axis=1))
    pred_days = 7.0 * survival[:, :12].sum(axis=1)
    out["care_duration_days"] = {
        "observed_mean": round(float(obs.mean()), 2),
        "predicted_mean": round(float(pred_days.mean()), 2),
        "mean_abs_error": round(float(np.mean(np.abs(pred_days - obs))), 2),
        "bias_pred_minus_obs": round(float(pred_days.mean() - obs.mean()), 2),
    }
    lo10, _ = qbounds(cif, 0.10); _, hi90 = qbounds(cif, 0.90)
    lo25, _ = qbounds(cif, 0.25); _, hi75 = qbounds(cif, 0.75)
    _, hi80 = qbounds(cif, 0.80)
    out["quantile_coverage"] = {
        "central_80_interval_q10_q90": round(float(np.mean((obs >= lo10) & (obs <= hi90))), 4),
        "central_50_interval_q25_q75": round(float(np.mean((obs >= lo25) & (obs <= hi75))), 4),
        "target_80_at_or_below_q80": round(float(np.mean(obs <= hi80)), 4),
    }
    out["target_80"] = {
        "requested_days_mean": round(float(hi80.mean()), 2),
        "shortfall_rate": round(float(np.mean(obs > hi80)), 4),
        "mean_shortfall_days": round(float(np.maximum(0.0, obs - hi80).mean()), 2),
        "mean_excess_requested_days": round(float(np.maximum(0.0, hi80 - obs).mean()), 2),
        "pinball_loss_q80": round(pinball(obs, hi80, 0.80), 4),
    }
    out["quantile_loss"] = {
        f"q{int(tau * 100):02d}": round(pinball(obs, qbounds(cif, tau)[1], tau), 4)
        for tau in (0.10, 0.25, 0.50, 0.75, 0.80, 0.90)
    }
    by_species: dict = {}
    for sp in ("Dog", "Cat"):
        mask = (eval_df["animal_type"] == sp).to_numpy()
        if mask.sum() == 0:
            continue
        y = ((ev == 1) & (los < 84))[mask].astype(int)
        prob = cif[mask, 11, 1]
        by_species[sp] = {
            "n": int(mask.sum()),
            "adoption_brier": round(float(brier_score_loss(y, prob)), 4),
            "adoption_auroc": round(float(roc_auc_score(y, prob)), 4) if len(np.unique(y)) == 2 else None,
            "adoption_mean_pred": round(float(prob.mean()), 4),
            "adoption_observed": round(float(y.mean()), 4),
            "target_80_at_or_below_q80": round(float(np.mean(obs[mask] <= hi80[mask])), 4),
            "duration_mae_days": round(float(np.mean(np.abs(pred_days[mask] - obs[mask]))), 2),
            "duration_bias_days": round(float(pred_days[mask].mean() - obs[mask].mean()), 2),
            "pinball_loss_q80": round(pinball(obs[mask], hi80[mask], 0.80), 4),
        }
    out["by_species"] = by_species
    return out


def train_from_episodes(frame: pd.DataFrame):
    X, y, sw = ms.build_training_arrays(frame, include_site=False, equal_shelter_weights=True)
    model = ms.fit_model(X, y, sw)
    del X, y
    return model, len(sw)


def _flatten(node: dict, nodes: list) -> int:
    idx = len(nodes)
    nodes.append(None)
    if "leaf_value" in node:
        nodes[idx] = [-1, 0.0, -1, -1, round(float(node["leaf_value"]), 8)]
    else:
        feat = int(node["split_feature"])
        thr = round(float(node["threshold"]), 6)
        left = _flatten(node["left_child"], nodes)
        right = _flatten(node["right_child"], nodes)
        nodes[idx] = [feat, thr, left, right, 0.0]
    return idx


def export_compact(model, metadata: dict) -> dict:
    dump = model.booster_.dump_model()
    num_class = int(dump.get("num_class", 5))
    trees_by_class: list[list] = [[] for _ in range(num_class)]
    for info in dump["tree_info"]:
        cls = int(info["tree_index"]) % num_class
        nodes: list = []
        _flatten(info["tree_structure"], nodes)
        trees_by_class[cls].append(nodes)
    artifact = {
        "schema": "pawdividend.care_runway.v1",
        "artifact_id": "pawdividend_care_runway_release_v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "classes": list(CLASS_NAMES),
        "horizon_weeks": int(ms.H),
        "horizon_days": int(ms.HD),
        "feature_order": list(metadata["feature_order"]),
        "trees_by_class": trees_by_class,
        **metadata,
    }
    return artifact


def planner_kwargs(row) -> dict:
    def maybe_float(value):
        return None if pd.isna(value) else float(value)
    def maybe_bool(value):
        return None if pd.isna(value) else bool(value)
    itype = row.intake_type_h if row.intake_type_h in {"Stray", "Owner_Surrender", "Other"} else None
    cond = row.intake_condition_h if row.intake_condition_h in {
        "Normal", "Injured", "Sick_or_Medical", "Other"} else None
    return {
        "species": row.animal_type,
        "age_months": maybe_float(row.age_months),
        "is_mixed_breed": maybe_bool(row.is_mixed_breed),
        "is_neutered": maybe_bool(row.neutered_at_intake),
        "intake_type": itype,
        "intake_condition": cond,
    }


def main() -> int:
    t0 = time.time()
    df = pd.read_parquet(IN)
    fit_all = df[df["period"] == "fit"].copy()
    eval_all = df[df["period"] == "eval"].copy()
    release_fit = fit_all[fit_all["shelter"].isin(RELEASE_SHELTERS)].copy()
    print(f"[6b] loaded {len(df)} episodes; release_fit={len(release_fit)} ({time.time() - t0:.1f}s)", flush=True)

    release_model, release_rows = train_from_episodes(release_fit)
    print(f"[6b] release candidate fitted rows={release_rows} ({time.time() - t0:.1f}s)", flush=True)
    five_model, five_rows = train_from_episodes(fit_all)
    print(f"[6b] five-shelter comparison model fitted rows={five_rows} ({time.time() - t0:.1f}s)", flush=True)

    aj3 = ms.aj_table(release_fit)
    aj_local = {s: ms.aj_table(fit_all[fit_all["shelter"] == s]) for s in ALL_SHELTERS}

    def curves_model(model, ev):
        return ms.cif_from_probs_vec(ms.predict_probs_weeks(model, ev, include_site=False))

    def curves_aj(table, ev):
        return ms.curves_from_aj(table, ev)

    internal: dict = {}
    for s in RELEASE_SHELTERS:
        ev = eval_all[eval_all["shelter"] == s].copy()
        results: dict = {}
        for name, model in (("release_candidate", release_model), ("five_shelter_model", five_model)):
            c, S = curves_model(model, ev)
            results[name] = evaluate_planning(ev, c, S)
        c, S = curves_aj(aj3, ev)
        results["pooled3_aj_baseline"] = evaluate_planning(ev, c, S)
        c, S = curves_aj(aj_local[s], ev)
        results["domain_local_aj_baseline"] = evaluate_planning(ev, c, S)
        internal[s] = {"n_eval": int(len(ev)), "models": results}
        print(f"[6b] internal {s} n={len(ev)} release84={results['release_candidate']['adoption']['day_84']} ({time.time() - t0:.1f}s)", flush=True)

    external: dict = {}
    for s in EXTERNAL_SHELTERS:
        ev = eval_all[eval_all["shelter"] == s].copy()
        cutoff = pd.Timestamp(EVAL_START[s], tz="UTC") - pd.Timedelta(days=84)
        aligned_fit = release_fit[release_fit["intake_date"] <= cutoff].copy()
        overlap_share = float((release_fit["intake_date"] > cutoff).mean())
        aligned_model, aligned_rows = train_from_episodes(aligned_fit)
        results = {}
        for name, model in (("release_candidate", release_model),
                            ("release_candidate_temporally_aligned", aligned_model),
                            ("five_shelter_model", five_model)):
            c, S = curves_model(model, ev)
            results[name] = evaluate_planning(ev, c, S)
        c, S = curves_aj(aj3, ev)
        results["pooled3_aj_baseline"] = evaluate_planning(ev, c, S)
        c, S = curves_aj(aj_local[s], ev)
        results["domain_local_aj_baseline"] = evaluate_planning(ev, c, S)
        external[s] = {
            "n_eval": int(len(ev)),
            "eval_window_start": EVAL_START[s],
            "previously_examined_disclosure": (
                "Sonoma and Dallas outcomes were examined in Phase 6A.1 and Phase 6B; they are "
                "previously examined external domains, not prospectively untouched holdouts."),
            "release_training_overlap_share_after_cutoff": round(overlap_share, 4),
            "temporally_aligned_training_episodes": int(aligned_rows),
            "training_shelters_used": list(RELEASE_SHELTERS),
            "models": results,
        }
        print(f"[6b] external {s} n={len(ev)} release84={results['release_candidate']['adoption']['day_84']} aligned84={results['release_candidate_temporally_aligned']['adoption']['day_84']} ({time.time() - t0:.1f}s)", flush=True)
        del aligned_model

    def summarise(results: dict) -> dict:
        out: dict = {}
        first = next(iter(results.values()))["models"]
        for model_name in first:
            rows = [r["models"][model_name] for r in results.values() if model_name in r["models"]]

            def mean_of(getter):
                values = [getter(m) for m in rows]
                values = [v for v in values if v is not None]
                return round(float(np.mean(values)), 4) if values else None

            out[model_name] = {
                "adoption_brier_28": mean_of(lambda m: m["adoption"]["day_28"]["brier"]),
                "adoption_brier_84": mean_of(lambda m: m["adoption"]["day_84"]["brier"]),
                "adoption_auroc_84": mean_of(lambda m: m["adoption"]["day_84"]["auroc"]),
                "other_exit_auroc_84": mean_of(lambda m: m["other_exit_84"]["auroc"]),
                "duration_mae_days": mean_of(lambda m: m["care_duration_days"]["mean_abs_error"]),
                "duration_bias_days": mean_of(lambda m: m["care_duration_days"]["bias_pred_minus_obs"]),
                "central_80_interval_coverage": mean_of(lambda m: m["quantile_coverage"]["central_80_interval_q10_q90"]),
                "target_80_coverage": mean_of(lambda m: m["quantile_coverage"]["target_80_at_or_below_q80"]),
                "shortfall_rate": mean_of(lambda m: m["target_80"]["shortfall_rate"]),
                "mean_shortfall_days": mean_of(lambda m: m["target_80"]["mean_shortfall_days"]),
                "mean_excess_requested_days": mean_of(lambda m: m["target_80"]["mean_excess_requested_days"]),
                "pinball_loss_q80": mean_of(lambda m: m["target_80"]["pinball_loss_q80"]),
                "pinball_loss_q50": mean_of(lambda m: m["quantile_loss"]["q50"]),
            }
        return out

    internal_summary = summarise(internal)
    external_summary = summarise(external)

    training_windows = {}
    for s in RELEASE_SHELTERS:
        sub = release_fit[release_fit["shelter"] == s]
        training_windows[s] = {
            "episodes": int(len(sub)),
            "min_intake_date": str(sub["intake_date"].min()),
            "max_intake_date": str(sub["intake_date"].max()),
        }
    feature_order = list(ms.design_matrix(df.head(5), include_site=False).columns) + ["week"]
    hyperparameters = {
        "n_estimators": 100, "num_leaves": 15, "learning_rate": 0.06,
        "min_child_samples": 200, "subsample": 0.9, "colsample_bytree": 0.9,
        "random_state": 42, "shelter_weighting": "equal total weight per shelter",
    }
    limitations = [
        "Trained only on US municipal/county shelters (Austin TX public domain, Long Beach CA CC BY 4.0, Louisville KY PDDL); no Malaysian or Southeast Asian shelter data.",
        "External evaluation domains Sonoma and Dallas were already examined in Phase 6A.1 and Phase 6B; they are not prospectively untouched holdouts. Dallas is activity-based and lacks age/sex fields.",
        "Feature availability differs by shelter; missingness patterns (age missing, breed missing, condition unknown) can act as unintended shelter identifiers.",
        "Adoption and care-duration levels are only moderately calibrated; US shelter base rates are not Malaysian base rates.",
        "Predictions are restricted to an 84-day horizon; durations beyond day 84 are right-censored.",
        "The suggested target is a planning estimate only: it is not a guarantee of fundraising coverage and never sets eligibility, priority, ranking or funding.",
        "Daily care cost is operator-supplied; cost is not modelled or validated.",
    ]
    metadata = {
        "model_family": (
            "Discrete-time weekly multiclass competing-risks gradient-boosted trees "
            "(release candidate: Austin + Long Beach + Louisville; 12 weekly bins; 4 competing causes)"),
        "training_shelters": list(RELEASE_SHELTERS),
        "training_sources": [
            {"shelter": s, "licence": TRAINING_LICENCES[s], **training_windows[s]}
            for s in RELEASE_SHELTERS
        ],
        "external_evaluation_domains": list(EXTERNAL_SHELTERS),
        "external_evaluation_disclosure": (
            "Sonoma and Dallas were used for external evaluation only and were previously "
            "examined in Phase 6A.1 and Phase 6B; they are not prospectively untouched holdouts."),
        "external_domains_used_for_training": False,
        "petfinder_weights_used": False,
        "restricted_data_used": False,
        "hyperparameters": hyperparameters,
        "feature_order": feature_order,
        "planning": {
            "typical_target_quantile": 0.8, "conservative_target_quantile": 0.9,
            "central_interval": [0.1, 0.9], "rounding_cents": 100,
            "min_target_cents": 100, "horizon_cap_days": 84,
            "operator_override_allowed": True,
        },
        "limitations": limitations,
        "provenance": {
            "phase": "6B",
            "training_protocol": "Harmonized Phase 6A.1 episodes; fit periods only; no evaluation cohort was used for fitting.",
            "training_shelters_used": list(RELEASE_SHELTERS),
            "episodes_used": int(release_rows),
            "external_domains_not_used_for_fitting": list(EXTERNAL_SHELTERS),
            "external_domains_previously_examined": True,
            "evaluation_cohorts_used_for_fitting": False,
            "austin_2023_2025_holdout_used": False,
            "contains_row_level_data": False,
            "licence": "MIT code; trained only on public-domain / CC BY 4.0 / PDDL shelter data",
        },
    }

    artifact = export_compact(release_model, metadata)
    MODEL_OUT.write_text(json.dumps(artifact, separators=(",", ":")), encoding="utf-8")
    print(f"[6b] wrote compact artifact {MODEL_OUT.stat().st_size} bytes ({time.time() - t0:.1f}s)", flush=True)

    from pawdividend.care_runway import FEATURE_ORDER, CareRunwayPlanner
    assert tuple(feature_order) == FEATURE_ORDER, (feature_order, FEATURE_ORDER)
    planner = CareRunwayPlanner(MODEL_OUT)
    assert planner.available, planner._error

    sample = eval_all.sample(300, random_state=7)
    lgbm_probs = ms.predict_probs_weeks(release_model, sample, include_site=False)
    max_diff = 0.0
    for i, (_, row) in enumerate(sample.iterrows()):
        weekly = planner.weekly_probabilities(**planner_kwargs(row))
        diff = float(np.max(np.abs(np.asarray(weekly) - lgbm_probs[i])))
        max_diff = max(max_diff, diff)
    parity = {
        "sample_size": int(len(sample)), "weeks": 12, "classes": 5,
        "max_abs_probability_difference": round(max_diff, 10),
        "threshold": 1e-6, "passed": bool(max_diff < 1e-6),
    }
    print(f"[6b] pure-Python parity max_diff={max_diff:.3e} passed={parity['passed']} ({time.time() - t0:.1f}s)", flush=True)

    bench_rows = [planner_kwargs(row) for _, row in sample.head(40).iterrows()]
    t_bench = time.perf_counter()
    for kwargs in bench_rows:
        planner.score(species=kwargs["species"], age_months=kwargs["age_months"],
                      is_mixed_breed=kwargs["is_mixed_breed"], is_neutered=kwargs["is_neutered"],
                      intake_type=kwargs["intake_type"], intake_condition=kwargs["intake_condition"],
                      daily_cost_cents=2500, currency="MYR", scenario="typical")
    elapsed = time.perf_counter() - t_bench
    benchmark = {
        "profiles": len(bench_rows), "total_seconds": round(elapsed, 4),
        "ms_per_profile_pure_python": round(1000.0 * elapsed / len(bench_rows), 2),
        "paid_api_used": False, "runtime_dependency": "pure Python standard library",
    }

    artifact["scorer_parity"] = parity
    artifact["inference_benchmark"] = benchmark
    MODEL_OUT.write_text(json.dumps(artifact, separators=(",", ":")), encoding="utf-8")
    size_bytes = MODEL_OUT.stat().st_size
    print(f"[6b] final artifact {size_bytes} bytes; benchmark {benchmark} ({time.time() - t0:.1f}s)", flush=True)

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "PHASE6B care-runway release candidate (Austin + Long Beach + Louisville)",
        "protocol": (
            "Release candidate trained only on Austin, Long Beach and Louisville fit periods "
            "(equal total weight per shelter, same hyperparameters as Phase 6A.1). Sonoma and "
            "Dallas were used for external evaluation only; both had already been examined in "
            "Phase 6A.1 and are NOT prospectively untouched holdouts. Comparisons: five-shelter "
            "model, pooled 3-shelter Aalen-Johansen species x age baseline and domain-local AJ "
            "baseline. No tuning on evaluation cohorts."),
        "training_shelters": list(RELEASE_SHELTERS),
        "external_evaluation_domains": list(EXTERNAL_SHELTERS),
        "disclosures": [
            "Sonoma and Dallas outcomes were examined in Phase 6A.1 and Phase 6B; they are previously examined external domains, not prospectively untouched holdouts.",
            "Release candidate training includes Long Beach fit (<2024) and Louisville fit (<2025); overlap share after each external evaluation cutoff is reported per domain.",
            "Central 80% interval coverage (observed inside q10-q90) and 80th-percentile target coverage (observed <= q80) are different statistics and are reported separately.",
            "No Malaysian or Southeast Asian data was used for training or evaluation; no local calibration is claimed.",
        ],
        "training_windows": training_windows,
        "release_candidate": {
            "artifact": "src/pawdividend/models/care_runway_release_v1.json",
            "artifact_bytes": int(size_bytes),
            "feature_order": feature_order,
            "hyperparameters": hyperparameters,
            "scorer_parity": parity,
            "inference_benchmark": benchmark,
        },
        "internal_chronological": internal,
        "external_evaluation": external,
        "macro_summary": {"internal_chronological": internal_summary, "external_evaluation": external_summary},
        "limitations": limitations,
        "runtime_seconds": round(time.time() - t0, 1),
    }
    ART.write_text(json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8")
    print("[6b] wrote", ART, "runtime", report["runtime_seconds"], "s")
    print(json.dumps(internal_summary, indent=2))
    print(json.dumps(external_summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
