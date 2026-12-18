#!/usr/bin/env python3
"""Phase 6A.1 — multi-shelter validation of care-runway competing-risks models.

Compares: Austin-only ML; pooled multi-shelter ML; pooled + site indicator; leave-one-
shelter-out pooled; leave-one-shelter-out pooled + site calibration (one hazard-scale
alpha fitted on the held-out shelter's FIT period only); shelter-specific Aalen-Johansen
species x age baseline; pooled AJ baseline. Metrics are product-focused: adoption CIF
Brier/AUROC, care-duration error, interval/quantile coverage, 80th-pct funding-target
shortfall and excess requested days, and subgroup performance.
"""
from __future__ import annotations

import json, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / "data" / "derived" / "phase6a1_harmonized_episodes.parquet"
OUT = ROOT / "artifacts" / "public" / "phase6a1_multi_shelter_validation.json"
H = 12  # weeks 0..11 = 84 days
HD = 84
SHELTERS = ["austin", "sonoma", "long_beach", "louisville", "dallas"]
EVENT_TO_CODE = {"Adoption": 1, "Transfer": 2, "Other_Exit": 2, "Return_to_Owner": 3, "Euthanasia_Died": 4, "Censored": 0}


def prep_times(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    ev = df["event"].map(EVENT_TO_CODE).fillna(0).astype(int).to_numpy()
    los = df["los_days"].to_numpy(dtype=float)
    within = (ev > 0) & (los < HD)
    ew = np.where(within, np.minimum(H - 1, np.floor(los / 7.0).astype(int)), 99)
    lw = np.where(within, ew, np.minimum(H - 1, np.floor(los / 7.0).astype(int))).astype(int)
    df["event_code"] = ev; df["event_week"] = ew; df["last_week"] = lw
    return df


def design_matrix(df: pd.DataFrame, include_site: bool = False) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    age = pd.to_numeric(df["age_months"], errors="coerce").to_numpy(dtype=float)
    age_c = np.clip(np.where(np.isnan(age), 0.0, age), 0.0, 240.0)
    out["cat"] = (df["animal_type"] == "Cat").astype(np.float32)
    out["log_age"] = np.log1p(age_c).astype(np.float32)
    out["log_age_sq"] = (out["log_age"] ** 2).astype(np.float32)
    out["age_missing"] = np.isnan(age).astype(np.float32)
    mix = pd.to_numeric(df["is_mixed_breed"], errors="coerce")
    out["mixed"] = mix.fillna(0).astype(np.float32); out["mixed_missing"] = mix.isna().astype(np.float32)
    neu = pd.to_numeric(df["neutered_at_intake"], errors="coerce")
    out["neutered"] = neu.fillna(0).astype(np.float32); out["neutered_missing"] = neu.isna().astype(np.float32)
    it = df["intake_type_h"].fillna("Unknown")
    out["it_stray"] = (it == "Stray").astype(np.float32)
    out["it_owner"] = (it == "Owner_Surrender").astype(np.float32)
    out["it_other"] = (it == "Other").astype(np.float32)
    cnd = df["intake_condition_h"].fillna("Unknown")
    out["cond_normal"] = (cnd == "Normal").astype(np.float32)
    out["cond_injured"] = (cnd == "Injured").astype(np.float32)
    out["cond_sick"] = (cnd == "Sick_or_Medical").astype(np.float32)
    out["cond_other"] = (cnd == "Other").astype(np.float32)
    if include_site:
        for s in SHELTERS:
            out[f"site_{s}"] = (df["shelter"] == s).astype(np.float32)
    return out


def build_training_arrays(df: pd.DataFrame, include_site: bool = False, equal_shelter_weights: bool = True):
    df = prep_times(df)
    F = design_matrix(df, include_site).to_numpy(dtype=np.float32)
    counts = df["last_week"].to_numpy(dtype=int) + 1
    idx = np.repeat(np.arange(len(df)), counts)
    starts = np.repeat(np.cumsum(counts) - counts, counts)
    week = (np.arange(len(idx)) - starts).astype(np.float32)
    X = np.empty((len(idx), F.shape[1] + 1), dtype=np.float32)
    X[:, :-1] = F[idx]; X[:, -1] = week
    ev = df["event_code"].to_numpy(dtype=int); ew = df["event_week"].to_numpy(dtype=int)
    ev_rep = np.repeat(ev, counts); ew_rep = np.repeat(ew, counts)
    y = np.zeros(len(idx), dtype=np.int8)
    hit = (ev_rep > 0) & (week == ew_rep)
    y[hit] = ev_rep[hit]
    if equal_shelter_weights:
        n_s = df["shelter"].value_counts().to_dict()
        w_ep = df["shelter"].map(lambda s: 1.0 / n_s[s]).to_numpy(dtype=float)
        w_ep = w_ep / w_ep.mean()
        sw = np.repeat(w_ep, counts).astype(np.float32)
    else:
        sw = None
    return X, y, sw


def predict_probs_weeks(model, df: pd.DataFrame, include_site: bool):
    F = design_matrix(df, include_site).to_numpy(dtype=np.float32)
    n = len(df); probs = np.zeros((n, H, 5), dtype=float)
    if n == 0:
        return probs
    for k in range(H):
        Xk = np.empty((n, F.shape[1] + 1), dtype=np.float32)
        Xk[:, :-1] = F; Xk[:, -1] = k
        probs[:, k, :] = model.predict_proba(Xk)
    return probs


def cif_from_probs_vec(probs: np.ndarray):
    n = probs.shape[0]
    cif = np.zeros((n, H, 5), dtype=float)
    S = np.ones((n, H), dtype=float)
    surv = np.ones(n, dtype=float)
    for k in range(H):
        S[:, k] = surv
        if k:
            cif[:, k, :] = cif[:, k - 1, :]
        cif[:, k, 1:] += surv[:, None] * probs[:, k, 1:]
        surv = surv * probs[:, k, 0]
    return cif, S


def hazard_table(df_fit: pd.DataFrame) -> np.ndarray:
    df_fit = prep_times(df_fit)
    ev = df_fit["event_code"].to_numpy(); ew = df_fit["event_week"].to_numpy(); lw = df_fit["last_week"].to_numpy()
    haz = np.zeros((H, 5), dtype=float)
    for k in range(H):
        denom = max(1.0, float((lw >= k).sum()))
        for c in (1, 2, 3, 4):
            haz[k, c] = float(((ew == k) & (ev == c)).sum() / denom)
        haz[k, 0] = max(0.001, 1.0 - haz[k, 1:].sum())
    return haz


def cif_from_haz(haz: np.ndarray):
    cif = np.zeros((H, 5), dtype=float); S = np.ones(H, dtype=float); surv = 1.0
    for k in range(H):
        S[k] = surv
        if k: cif[k] = cif[k - 1].copy()
        cif[k, 1:] += surv * haz[k, 1:]
        surv *= haz[k, 0]
    return cif, S


def aj_table(df_fit: pd.DataFrame, min_group: int = 100):
    overall = cif_from_haz(hazard_table(df_fit))
    groups = {}
    for key, sub in df_fit.groupby(["animal_type", "age_band"]):
        if len(sub) >= min_group:
            groups[key] = cif_from_haz(hazard_table(sub))
    return {"overall": overall, "groups": groups}


def curves_from_aj(table, eval_df: pd.DataFrame):
    n = len(eval_df)
    cif = np.zeros((n, H, 5), dtype=float); S = np.ones((n, H), dtype=float)
    overall_cif, overall_S = table["overall"]
    keys = list(zip(eval_df["animal_type"].tolist(), eval_df["age_band"].tolist()))
    for i, k in enumerate(keys):
        c, s = table["groups"].get(k, (overall_cif, overall_S))
        cif[i] = c; S[i] = s
    return cif, S


def scale_probs(probs: np.ndarray, alpha: float) -> np.ndarray:
    causes = probs[:, :, 1:] * alpha
    s = causes.sum(axis=2, keepdims=True)
    scale = np.where(s > 0.999, 0.999 / np.maximum(s, 1e-9), 1.0)
    causes = causes * scale
    p0 = np.clip(1.0 - causes.sum(axis=2, keepdims=True), 0.001, 1.0)
    # renormalise total to 1 after clipping p0
    tot = p0 + causes.sum(axis=2, keepdims=True)
    out = np.concatenate([p0, causes], axis=2) / tot
    return out


def metric_pair(y, p):
    y = np.asarray(y); p = np.asarray(p)
    return {"n": int(len(y)), "brier": round(float(brier_score_loss(y, p)), 4),
            "auroc": round(float(roc_auc_score(y, p)), 4) if len(np.unique(y)) == 2 else None,
            "mean_pred": round(float(p.mean()), 4), "observed": round(float(y.mean()), 4)}


def evaluate_curves(eval_df: pd.DataFrame, cif: np.ndarray, S: np.ndarray) -> dict:
    ev = pmap = eval_df["event"].map(EVENT_TO_CODE).fillna(0).astype(int).to_numpy()
    los = eval_df["los_days"].to_numpy(dtype=float)
    obs_days = np.minimum(los, 84.0)
    out = {"n": int(len(eval_df)), "adoption": {}}
    for h in (4, 8, 12):
        y = ((ev == 1) & (los < 7 * h)).astype(int)
        out["adoption"][f"day_{7*h}"] = metric_pair(y, cif[:, h - 1, 1])
    y_other = (((ev >= 2) & (ev <= 4)) & (los < 84)).astype(int)
    out["other_exit_84"] = metric_pair(y_other, cif[:, 11, 2:5].sum(axis=1))
    pred_days = 7.0 * S[:, :12].sum(axis=1)
    out["care_duration_days"] = {
        "observed_mean": round(float(obs_days.mean()), 2), "predicted_mean": round(float(pred_days.mean()), 2),
        "mean_abs_error": round(float(np.mean(np.abs(pred_days - obs_days))), 2),
        "bias_pred_minus_obs": round(float(pred_days.mean() - obs_days.mean()), 2),
    }
    cum_exit = cif[:, :, 1:].sum(axis=2)
    def qbounds(q):
        reached = cum_exit >= q
        idx = np.argmax(reached, axis=1)
        none = ~reached.any(axis=1)
        lo = np.where(none, 0.0, 7.0 * idx)
        hi = np.where(none, 84.0, 7.0 * (idx + 1))
        return lo, hi
    lo10, _ = qbounds(0.1); _, hi90 = qbounds(0.9)
    lo25, _ = qbounds(0.25); _, hi75 = qbounds(0.75)
    _, hi80 = qbounds(0.8)
    out["quantile_coverage"] = {
        "coverage_50_interval_q25_q75": round(float(np.mean((obs_days >= lo25) & (obs_days <= hi75))), 4),
        "coverage_80_interval_q10_q90": round(float(np.mean((obs_days >= lo10) & (obs_days <= hi90))), 4),
    }
    shortfall_days = np.maximum(0.0, obs_days - hi80)
    excess_days = np.maximum(0.0, hi80 - obs_days)
    out["fundraising_target_q80"] = {
        "requested_days_mean": round(float(hi80.mean()), 2),
        "shortfall_rate": round(float(np.mean(obs_days > hi80)), 4),
        "mean_shortfall_days": round(float(shortfall_days.mean()), 2),
        "mean_excess_requested_days": round(float(excess_days.mean()), 2),
    }
    # subgroup by species (adoption day84 and target shortfall)
    by_sp = {}
    for sp in ("Dog", "Cat"):
        m = (eval_df["animal_type"] == sp).to_numpy()
        if m.sum() > 0:
            y = ((ev == 1) & (los < 84))[m].astype(int)
            by_sp[sp] = {
                "n": int(m.sum()),
                "adoption_brier": round(float(brier_score_loss(y, cif[m, 11, 1])), 4),
                "adoption_auroc": round(float(roc_auc_score(y, cif[m, 11, 1])), 4) if len(np.unique(y)) == 2 else None,
                "target_shortfall_rate": round(float(np.mean(obs_days[m] > hi80[m])), 4),
            }
    out["by_species"] = by_sp
    return out


def fit_model(X, y, sw):
    m = LGBMClassifier(objective="multiclass", num_class=5, n_estimators=100, num_leaves=15,
                       learning_rate=0.06, min_child_samples=200, subsample=0.9, colsample_bytree=0.9,
                       random_state=42, n_jobs=4, verbosity=-1, deterministic=True)
    m.fit(X, y, sample_weight=sw)
    return m


def main() -> int:
    t0 = time.time()
    df = pd.read_parquet(IN)
    fit_all = df[df["period"] == "fit"].copy()
    print(f"[multi] loaded {len(df)} episodes; fit {len(fit_all)}; eval {int((df['period']=='eval').sum())} ({time.time()-t0:.1f}s)", flush=True)
    # --- Austin-only model ---
    austin_fit = fit_all[fit_all["shelter"] == "austin"].copy()
    Xa, ya, swa = build_training_arrays(austin_fit, include_site=False, equal_shelter_weights=False)
    print(f"[multi] austin-only rows={len(Xa)} ({time.time()-t0:.1f}s)", flush=True)
    austin_model = fit_model(Xa, ya, swa)
    print(f"[multi] austin-only fit done ({time.time()-t0:.1f}s)", flush=True)
    # --- pooled models ---
    Xp, yp, swp = build_training_arrays(fit_all, include_site=False, equal_shelter_weights=True)
    print(f"[multi] pooled rows={len(Xp)} ({time.time()-t0:.1f}s)", flush=True)
    pooled_model = fit_model(Xp, yp, swp)
    print(f"[multi] pooled fit done ({time.time()-t0:.1f}s)", flush=True)
    Xps, yps, swps = build_training_arrays(fit_all, include_site=True, equal_shelter_weights=True)
    pooled_site_model = fit_model(Xps, yps, swps)
    print(f"[multi] pooled+site fit done ({time.time()-t0:.1f}s)", flush=True)
    del Xa, ya, Xp, yp, Xps, yps

    # --- Baselines ---
    shelter_aj = {s: aj_table(fit_all[fit_all["shelter"] == s]) for s in SHELTERS}
    pooled_aj = aj_table(fit_all)

    def eval_model_on_shelter(model, eval_df, include_site):
        probs = predict_probs_weeks(model, eval_df, include_site)
        cif, S = cif_from_probs_vec(probs)
        return cif, S, probs

    chronological = {}
    for s in SHELTERS:
        ev = df[(df["shelter"] == s) & (df["period"] == "eval")].copy()
        res = {"n_eval": int(len(ev)), "models": {}}
        # baselines
        c, S = curves_from_aj(shelter_aj[s], ev); res["models"]["shelter_aj_baseline"] = evaluate_curves(ev, c, S)
        c, S = curves_from_aj(pooled_aj, ev); res["models"]["pooled_aj_baseline"] = evaluate_curves(ev, c, S)
        for name, model, site in (("austin_only", austin_model, False), ("pooled", pooled_model, False), ("pooled_site", pooled_site_model, True)):
            c, S, _ = eval_model_on_shelter(model, ev, site)
            res["models"][name] = evaluate_curves(ev, c, S)
        chronological[s] = res
        print(f"[multi] chronological {s} n={len(ev)} adoption84 pooled={res['models']['pooled']['adoption']['day_84']} ({time.time()-t0:.1f}s)", flush=True)

    # --- LOSO + site calibration ---
    loso = {}
    for s in SHELTERS:
        train = fit_all[fit_all["shelter"] != s].copy()
        Xl, yl, swl = build_training_arrays(train, include_site=False, equal_shelter_weights=True)
        loso_model = fit_model(Xl, yl, swl)
        del Xl, yl
        ev = df[(df["shelter"] == s) & (df["period"] == "eval")].copy()
        res = {"n_eval": int(len(ev)), "n_train_episodes": int(len(train)), "models": {}}
        c, S = curves_from_aj(shelter_aj[s], ev); res["models"]["shelter_aj_baseline"] = evaluate_curves(ev, c, S)
        pooled_aj_other = aj_table(train)
        c, S = curves_from_aj(pooled_aj_other, ev); res["models"]["pooled_aj_baseline_loso"] = evaluate_curves(ev, c, S)
        c, S, _ = eval_model_on_shelter(austin_model, ev, False); res["models"]["austin_only"] = evaluate_curves(ev, c, S)
        c_l, S_l, probs_eval = eval_model_on_shelter(loso_model, ev, False)
        res["models"]["pooled_loso"] = evaluate_curves(ev, c_l, S_l)
        # Site calibration: alpha chosen on target shelter's FIT period (complete 84d) only
        cal_fit = fit_all[(fit_all["shelter"] == s) & (fit_all["complete84"])].copy()
        if len(cal_fit) > 200:
            probs_fit = predict_probs_weeks(loso_model, cal_fit, False)
            evf = cal_fit["event"].map(EVENT_TO_CODE).fillna(0).astype(int).to_numpy(); losf = cal_fit["los_days"].to_numpy()
            ys = [((evf == 1) & (losf < 7 * h)).astype(int) for h in (4, 8, 12)]
            best_alpha, best_obj = 1.0, 1e9
            for alpha in NPCALS:
                pf = scale_probs(probs_fit, alpha)
                cf, _ = cif_from_probs_vec(pf)
                obj = sum(brier_score_loss(ys[i], cf[:, (4, 8, 12)[i] - 1, 1]) for i in range(3)) / 3.0
                if obj < best_obj:
                    best_obj, best_alpha = obj, float(alpha)
            pe = scale_probs(probs_eval, best_alpha)
            ce, Se = cif_from_probs_vec(pe)
            res["models"]["pooled_loso_site_calibrated"] = evaluate_curves(ev, ce, Se)
            res["site_calibration"] = {"alpha": best_alpha, "calibration_fit_n": int(len(cal_fit)), "calibration_objective": round(float(best_obj), 5)}
        else:
            res["site_calibration"] = {"alpha": None, "reason": "insufficient complete-84 fit rows"}
        loso[s] = res
        print(f"[multi] LOSO {s} n={len(ev)} pooled_loso84={res['models']['pooled_loso']['adoption']['day_84']} alpha={res.get('site_calibration',{}).get('alpha')} ({time.time()-t0:.1f}s)", flush=True)
        del loso_model

    def macro(mode_results, model_name):
        vals = []
        for s, r in mode_results.items():
            m = r["models"].get(model_name)
            if m: vals.append((s, m))
        if not vals: return {}
        def mean_metric(path, key):
            arr = []
            for s, m in vals:
                v = m
                for p in path: v = v.get(p, {}) if isinstance(v, dict) else {}
                if key in v: arr.append(v[key])
            return round(float(np.mean(arr)), 4) if arr else None
        return {
            "shelters": [s for s, _ in vals],
            "adoption_brier_84_macro": mean_metric(["adoption", "day_84"], "brier"),
            "adoption_auroc_84_macro": mean_metric(["adoption", "day_84"], "auroc"),
            "adoption_brier_28_macro": mean_metric(["adoption", "day_28"], "brier"),
            "duration_mae_macro": mean_metric(["care_duration_days"], "mean_abs_error"),
            "bias_macro": mean_metric(["care_duration_days"], "bias_pred_minus_obs"),
            "coverage80_macro": mean_metric(["quantile_coverage"], "coverage_80_interval_q10_q90"),
            "shortfall_rate_macro": mean_metric(["fundraising_target_q80"], "shortfall_rate"),
            "mean_shortfall_days_macro": mean_metric(["fundraising_target_q80"], "mean_shortfall_days"),
            "mean_excess_days_macro": mean_metric(["fundraising_target_q80"], "mean_excess_requested_days"),
        }
    summary = {
        "chronological": {m: macro(chronological, m) for m in ("shelter_aj_baseline", "pooled_aj_baseline", "austin_only", "pooled", "pooled_site")},
        "loso": {m: macro(loso, m) for m in ("shelter_aj_baseline", "pooled_aj_baseline_loso", "austin_only", "pooled_loso", "pooled_loso_site_calibrated")},
    }
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "PHASE6A.1 multi-shelter care-runway validation",
        "protocol": "Harmonized episodes from five US municipal/county shelters. Fit/eval chronological windows per shelter; Austin preserved: fit<2020, eval 2021-2022, 2023-2025 excluded. LOSO: pooled trained on other shelters' fit periods; site-calibrated pooled uses one hazard-scale alpha fit on the held-out shelter's FIT period only. No tuning on eval cohorts.",
        "shelters": {s: {"fit_episodes": int((fit_all["shelter"] == s).sum()), "eval_episodes": int(((df["shelter"] == s) & (df["period"] == "eval")).sum())} for s in SHELTERS},
        "model": {"name": "discrete-time weekly multiclass competing-risks LightGBM", "H": H, "horizon_days": HD, "features_common": list(design_matrix(df.head(2), False).columns), "features_site": list(design_matrix(df.head(2), True).columns), "hyperparameters": {"n_estimators": 100, "num_leaves": 15, "learning_rate": 0.06, "min_child_samples": 200, "seed": 42}, "pooled_weights": "equal total weight per shelter", "site_calibration_grid": list(NPCALS)},
        "chronological": chronological,
        "leave_one_shelter_out": loso,
        "macro_summary": summary,
        "limitations": [
            "All sources are US municipal/county shelters; none are Malaysian. Transportability to Malaysian rescues is unvalidated.",
            "Feature availability differs by shelter: Louisville and Dallas lack age; Dallas lacks sex/neutered; Long Beach lacks breed/mixed; Louisville lacks condition. Missing indicators are used but site missingness may limit cross-site transfer.",
            "Dallas is an activity-based dataset; FOSTER/TREATMENT outcome rows were dropped as non-terminal and 0.4% rows have missing outcome date. Its episode definition differs from shelter stay tables.",
            "Outcome definitions and policies differ (e.g., foster, transfer, return-to-field/TNR, community cat programmes); coarse harmonization cannot remove all definitional differences.",
            "Austin 2021-2022 evaluation was visible to earlier development fits; 2023-2025 Austin holdout excluded. No prospectively untouched external test.",
            "Site-calibrated alpha is a single scalar hazard multiplier on the held-out shelter fit period; more flexible hierarchical site models were not justified by sample sizes and risk overfitting.",
            "Evaluation cohorts require complete 84-day follow-up; results do not cover animals with shorter follow-up; care-duration and target metrics are restricted to 84 days.",
            "Daily care cost is not part of this validation (products use operator-supplied costs); target metrics are expressed in days with the 80th percentile prediction rule.",
        ],
        "runtime_seconds": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print("wrote", OUT, "in", report["runtime_seconds"], "s")
    print(json.dumps(summary, indent=2))
    return 0


NPCALS = [round(x, 2) for x in np.arange(0.2, 2.51, 0.05)]

if __name__ == "__main__":
    raise SystemExit(main())
