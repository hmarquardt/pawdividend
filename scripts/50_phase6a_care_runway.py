#!/usr/bin/env python3
"""Phase 6A experiment B: data-driven care runway & fundraising target planning.

Reuses the public-domain City of Austin intake/outcome records and the existing
`aifurgood.austin_validation._construct_episodes` chronological episode builder.
Protocol mirrors the Phase 2B Austin freeze: fit pre-2020 intakes; evaluate on the
2021-2022 forward window and unseen animals; exclude 2023-2025 (previously frozen
holdout, NOT used or tuned on). A discrete-time (weekly) competing-risks model with
LightGBM is compared with non-parametric Aalen-Johansen baselines (overall, and
species x age band). Operator-supplied daily care cost is combined with predicted
time-in-care distributions to produce runway and target examples.
"""
from __future__ import annotations

import json, math, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.metrics import brier_score_loss, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from aifurgood.austin_validation import _construct_episodes  # noqa: E402
from aifurgood.governance import sha256_file  # noqa: E402

DATA = ROOT / "data" / "external" / "austin_animal_center"
OUT = ROOT / "artifacts" / "public" / "phase6a_care_runway.json"
HORIZON_WEEKS = 12  # weeks 0..11 -> through end of week 11 = 84 days
HORIZON_DAYS = 84
EVENT_MAP = {"Adoption": 1, "Transfer": 2, "Return_to_Owner": 3, "Euthanasia_Died": 4, "Other_Exit": 4}
EVENT_LABELS = {1: "Adoption", 2: "Transfer", 3: "Return_to_Owner", 4: "Euthanasia_Died_or_Other"}
AGE_BINS = [-2, -0.01, 3.0, 12.0, 36.0, 84.0, 10000.0]
AGE_LABELS = ["Unknown", "0-3m", "4-12m", "13-36m", "37-84m", ">84m"]


def age_bucket(age: pd.Series) -> pd.Series:
    return pd.cut(age.fillna(-1), bins=AGE_BINS, labels=AGE_LABELS).astype(str)


def prep_episodes(ep: pd.DataFrame) -> pd.DataFrame:
    ep = ep.copy()
    ep["event_code"] = ep["competing_event"].map(EVENT_MAP).fillna(0).astype(int)
    ep["age_bucket"] = age_bucket(ep["age_months"])
    los = ep["los_days"].to_numpy(dtype=float)
    ev = ep["event_code"].to_numpy(dtype=int)
    # Weekly event time: week 0 covers days [0,7); only events strictly before day 84 are events in the horizon.
    within = (ev > 0) & (los < HORIZON_DAYS)
    ew_raw = np.minimum(HORIZON_WEEKS - 1, np.floor(los / 7.0).astype(int))
    event_week = np.where(within, ew_raw, 99)
    last_week = np.where(within, event_week, np.minimum(HORIZON_WEEKS - 1, np.floor(los / 7.0).astype(int)))
    ep["event_week"] = event_week
    ep["last_week"] = last_week
    return ep


def build_weekly_rows(ep: pd.DataFrame, feature_cols: list[str]):
    n = len(ep)
    counts = ep["last_week"].to_numpy(dtype=int) + 1
    idx = np.repeat(np.arange(n), counts)
    starts = np.repeat(np.cumsum(counts) - counts, counts)
    week = np.arange(len(idx)) - starts
    ev = ep["event_code"].to_numpy(dtype=int)
    ew = ep["event_week"].to_numpy(dtype=int)
    ev_rep = np.repeat(ev, counts)
    ew_rep = np.repeat(ew, counts)
    label = np.zeros(len(idx), dtype=np.int8)
    hit = (ev_rep > 0) & (week == ew_rep)
    label[hit] = ev_rep[hit]
    base = ep[feature_cols].to_numpy(dtype=np.float32)
    X = np.empty((len(idx), len(feature_cols) + 1), dtype=np.float32)
    X[:, :len(feature_cols)] = base[idx]
    X[:, -1] = week.astype(np.float32)
    return X, label, week


def add_model_features(ep: pd.DataFrame, fit_intake_types: list[str], fit_conditions: list[str]) -> pd.DataFrame:
    out = pd.DataFrame(index=ep.index)
    age = ep["age_months"].to_numpy(dtype=float)
    age_clipped = np.clip(np.where(np.isnan(age), 0.0, age), 0.0, 240.0)
    out["cat"] = (ep["animal_type"] == "Cat").astype(np.float32)
    out["log_age"] = np.log1p(age_clipped).astype(np.float32)
    out["log_age_sq"] = (out["log_age"] ** 2).astype(np.float32)
    out["age_missing"] = np.isnan(age).astype(np.float32)
    out["mixed"] = ep["breed"].str.contains("Mix|/", case=False, na=False).astype(np.float32)
    out["breed_missing"] = ep["breed"].isna().astype(np.float32)
    out["neutered_at_intake"] = ep["sex_upon_intake"].str.contains("Spayed|Neutered", case=False, na=False).astype(np.float32)
    out["has_name"] = ep["has_name"].fillna(0).astype(np.float32)
    it = ep["intake_type"].fillna("Unknown").replace("", "Unknown")
    ic = ep["intake_condition"].fillna("Unknown").replace("", "Unknown")
    for v in fit_intake_types:
        out[f"it_{v}"] = (it == v).astype(np.float32)
    for v in fit_conditions:
        out[f"ic_{v}"] = (ic == v).astype(np.float32)
    return out


def hazard_table(ep_fit: pd.DataFrame) -> dict:
    """Empirical weekly cause-specific hazards from a fit cohort (Aalen-Johansen basis)."""
    at_risk = np.array([(ep_fit["last_week"].to_numpy() >= k).sum() for k in range(HORIZON_WEEKS)], dtype=float)
    ev = ep_fit["event_code"].to_numpy(); ew = ep_fit["event_week"].to_numpy()
    haz = np.zeros((HORIZON_WEEKS, 5), dtype=float)  # col0 no-event, col1..4 causes
    for k in range(HORIZON_WEEKS):
        denom = max(1.0, at_risk[k])
        for c in (1, 2, 3, 4):
            haz[k, c] = float(np.sum((ew == k) & (ev == c)) / denom)
        haz[k, 0] = max(0.0, 1.0 - haz[k, 1:].sum())
    return {"hazards": haz, "at_risk": at_risk.tolist()}


def cif_from_hazards(haz: np.ndarray) -> dict:
    """CIFs (weeks x causes) and survival at start of each week from hazard matrix."""
    S_start = np.ones(HORIZON_WEEKS); cif = np.zeros((HORIZON_WEEKS, 5))
    surv = 1.0
    for k in range(HORIZON_WEEKS):
        S_start[k] = surv
        cif[k] = (cif[k - 1].copy() if k else np.zeros(5)) + surv * haz[k]
        cif[k, 0] = 0.0
        surv *= haz[k, 0]
    return {"S_start": S_start, "cif": cif, "surv_end": surv}


def predicted_cif_from_probs(proba: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Convert per-week multiclass probs (weeks x 5) to CIF (weeks x 5) and S_start."""
    S_start = np.ones(HORIZON_WEEKS); cif = np.zeros((HORIZON_WEEKS, 5)); surv = 1.0
    for k in range(HORIZON_WEEKS):
        S_start[k] = surv
        cif[k] = cif[k - 1].copy() if k else np.zeros(5)
        cif[k, 1:] = cif[k, 1:] + surv * proba[k, 1:]
        surv *= proba[k, 0]
    return cif, S_start


def eval_metrics(y, p):
    y = np.asarray(y); p = np.asarray(p)
    out = {"n": int(len(y)), "observed_rate": round(float(y.mean()), 4), "mean_prediction": round(float(p.mean()), 4)}
    out["brier"] = round(float(brier_score_loss(y, p)), 4)
    out["auroc"] = round(float(roc_auc_score(y, p)), 4) if len(np.unique(y)) == 2 else None
    return out


def main() -> int:
    t0 = time.time()
    in_df = pd.read_csv(DATA / "aac_intakes_2013_2025.csv", low_memory=False)
    out_df = pd.read_csv(DATA / "aac_outcomes_2013_2025.csv", low_memory=False)
    ep, audit = _construct_episodes(in_df, out_df)
    ep = ep[ep["animal_type"].isin(["Dog", "Cat"])].copy()
    # Freeze: exclude 2023-2025 previously frozen holdout entirely
    ep = ep[ep["intake_dt"] < pd.Timestamp("2023-01-01", tz="UTC")].copy()
    ep = prep_episodes(ep)
    fit = ep[ep["intake_year"] < 2020].copy()
    forward = ep[ep["intake_year"].isin([2021, 2022])].copy()
    prior_ids = set(ep.loc[ep["intake_year"] < 2021, "animal_id"])
    unseen = forward[~forward["animal_id"].isin(prior_ids)].copy()
    # Complete 84-day follow-up required for evaluation cohorts
    def complete_mask(df):
        return (df["event_code"] > 0) | (df["los_days"] >= HORIZON_DAYS)
    forward = forward[complete_mask(forward)].copy()
    unseen = unseen[complete_mask(unseen)].copy()
    # Fixed category vocabularies from fit only
    fit_intake_types = fit["intake_type"].fillna("Unknown").replace("", "Unknown").value_counts().head(8).index.tolist()
    fit_conditions = fit["intake_condition"].fillna("Unknown").replace("", "Unknown").value_counts().head(8).index.tolist()

    Xfit_df = add_model_features(fit, fit_intake_types, fit_conditions)
    feature_cols = Xfit_df.columns.tolist()
    fit["intake_type"] = fit["intake_type"].fillna("Unknown")
    fit_rows = pd.concat([fit.drop(columns=[c for c in feature_cols if c in fit.columns], errors="ignore"), Xfit_df], axis=1)
    X_train, y_train, _ = build_weekly_rows(fit_rows, feature_cols)
    print(f"[runway] fit episodes={len(fit)} rows={len(X_train)} | forward={len(forward)} unseen={len(unseen)} | {time.time()-t0:.1f}s")

    model = LGBMClassifier(
        objective="multiclass", num_class=5, n_estimators=120, num_leaves=15,
        learning_rate=0.06, min_child_samples=200, subsample=0.9, colsample_bytree=0.9,
        random_state=42, n_jobs=4, verbosity=-1, deterministic=True,
    )
    model.fit(X_train, y_train)
    print(f"[runway] model fit done {time.time()-t0:.1f}s")

    # Baselines from fit cohorts
    base_all = hazard_table(fit)
    base_all_cif = cif_from_hazards(base_all["hazards"])
    base_age = {}
    for sp in ("Dog", "Cat"):
        for ab in AGE_LABELS:
            sub = fit[(fit["animal_type"] == sp) & (fit["age_bucket"] == ab)]
            if len(sub) >= 100:
                base_age[(sp, ab)] = cif_from_hazards(hazard_table(sub)["hazards"])

    def baseline_curves(eval_df):
        n = len(eval_df)
        cif_age = np.zeros((n, HORIZON_WEEKS, 5)); s_age = np.ones((n, HORIZON_WEEKS))
        cif_all = np.zeros((n, HORIZON_WEEKS, 5)); s_all = np.ones((n, HORIZON_WEEKS))
        for i, (_, row) in enumerate(eval_df.iterrows()):
            key = (row["animal_type"], row["age_bucket"])
            src = base_age.get(key, base_all_cif)
            cif_age[i] = src["cif"]; s_age[i] = src["S_start"]
            cif_all[i] = base_all_cif["cif"]; s_all[i] = base_all_cif["S_start"]
        return {"overall": (cif_all, s_all), "species_age": (cif_age, s_age)}

    def model_curves(eval_df):
        n = len(eval_df)
        Xe_df = add_model_features(eval_df, fit_intake_types, fit_conditions)
        feat = Xe_df.to_numpy(dtype=np.float32)
        probs = np.zeros((n, HORIZON_WEEKS, 5), dtype=float)
        for k in range(HORIZON_WEEKS):
            Xk = np.hstack([feat, np.full((n, 1), k, dtype=np.float32)])
            probs[:, k, :] = model.predict_proba(Xk)
        return probs

    def evaluate(set_name, eval_df):
        n = len(eval_df)
        probs = model_curves(eval_df)
        cif_m = np.zeros((n, HORIZON_WEEKS, 5)); S_m = np.ones((n, HORIZON_WEEKS))
        for i in range(n):
            cif_m[i], S_m[i] = predicted_cif_from_probs(probs[i])
        bases = baseline_curves(eval_df)
        ev = eval_df["event_code"].to_numpy(); ew = eval_df["event_week"].to_numpy()
        out = {"n": n, "horizons": {}}
        for h in (1, 4, 8, 12):
            y_adopt = ((ev == 1) & (ew <= h - 1)).astype(int)
            y_exit_other = ((ev >= 2) & (ew <= h - 1)).astype(int)
            preds = {"model": cif_m[:, h - 1, 1], "baseline_overall": bases["overall"][0][:, h - 1, 1], "baseline_species_age": bases["species_age"][0][:, h - 1, 1]}
            out["horizons"][f"day_{7*h}"] = {
                "adoption": {k: eval_metrics(y_adopt, p) for k, p in preds.items()},
                "other_exit": {k: eval_metrics(y_exit_other, cif_m[:, h - 1, 2:5].sum(axis=1) if k == "model" else bases["overall"][0][:, h - 1, 2:5].sum(axis=1) if k == "baseline_overall" else bases["species_age"][0][:, h - 1, 2:5].sum(axis=1)) for k in preds},
            }
        # Competing-outcome calibration at day 84
        comp = {}
        for c, lab in EVENT_LABELS.items():
            observed = ((ev == c) & (ew <= 11)).astype(float).mean()
            comp[lab] = {
                "observed_pct": round(100 * float(observed), 3),
                "model_mean_predicted_pct": round(100 * float(cif_m[:, 11, c].mean()), 3),
                "baseline_species_age_mean_pct": round(100 * float(bases["species_age"][0][:, 11, c].mean()), 3),
            }
        comp["Still_in_care"] = {
            "observed_pct": round(100 * float(((ev == 0) | ((ev > 0) & (ew > 11))).mean()), 3),
            "model_mean_predicted_pct": round(100 * float((1.0 - cif_m[:, 11, 1:].sum(axis=1)).mean()), 3),
            "baseline_species_age_mean_pct": round(100 * float((1.0 - bases["species_age"][0][:, 11, 1:].sum(axis=1)).mean()), 3),
        }
        # Restricted mean days in care through day 84
        obs_days = np.minimum(eval_df["los_days"].to_numpy(), 84.0)
        model_days = 7.0 * S_m[:, :12].sum(axis=1)
        base_days = 7.0 * bases["species_age"][1][:, :12].sum(axis=1)
        out["restricted_mean_days_84"] = {
            "observed_mean": round(float(obs_days.mean()), 2),
            "model_mean": round(float(model_days.mean()), 2),
            "baseline_species_age_mean": round(float(base_days.mean()), 2),
            "model_mae": round(float(np.mean(np.abs(model_days - obs_days))), 2),
            "baseline_mae": round(float(np.mean(np.abs(base_days - obs_days))), 2),
        }
        out["competing_outcomes_84d"] = comp
        # Calibration by species for adoption at day 84
        cal = {}
        for sp in ("Dog", "Cat"):
            m = (eval_df["animal_type"] == sp).to_numpy()
            if m.sum() > 0:
                cal[sp] = eval_metrics(((ev == 1) & (ew <= 11))[m], cif_m[m, 11, 1])
        out["adoption_84d_by_species"] = cal
        return out, probs, cif_m, S_m

    forward_eval, f_probs, f_cif, f_S = evaluate("forward", forward)
    unseen_eval, u_probs, u_cif, u_S = evaluate("unseen", unseen)

    # Subgroup sanity check for the illustrative profile (observations vs model)
    sub = forward[(forward["animal_type"] == "Dog") & forward["age_months"].between(24, 36) & forward["breed"].str.contains("Mix|/", case=False, na=False) & (forward["intake_type"] == "Stray") & (forward["intake_condition"] == "Normal")].copy()
    subgroup_check = {"n": int(len(sub))}
    if len(sub):
        sp = model_curves(sub); scif = np.zeros((len(sub), HORIZON_WEEKS, 5)); sS = np.ones((len(sub), HORIZON_WEEKS))
        for i in range(len(sub)):
            scif[i], sS[i] = predicted_cif_from_probs(sp[i])
        sev = sub["event_code"].to_numpy(); sew = sub["event_week"].to_numpy()
        subgroup_check.update({
            "observed_adopted_84d_pct": round(100 * float(((sev == 1) & (sew <= 11)).mean()), 2),
            "model_predicted_adopted_84d_pct": round(100 * float(scif[:, 11, 1].mean()), 2),
            "observed_transfer_84d_pct": round(100 * float(((sev == 2) & (sew <= 11)).mean()), 2),
            "model_predicted_transfer_84d_pct": round(100 * float(scif[:, 11, 2].mean()), 2),
            "observed_rto_84d_pct": round(100 * float(((sev == 3) & (sew <= 11)).mean()), 2),
            "model_predicted_rto_84d_pct": round(100 * float(scif[:, 11, 3].mean()), 2),
            "observed_restricted_mean_days_84": round(float(np.minimum(sub["los_days"].to_numpy(), 84.0).mean()), 2),
            "model_restricted_mean_days_84": round(float((7.0 * sS[:, :12].sum(axis=1)).mean()), 2),
        })
    print("[runway] subgroup sanity:", subgroup_check)

    # Representative operator-facing planning outputs (illustrative daily cost, hypothetical)
    profiles = [
        {"label": "Young adult dog — mixed, stray intake (illustrative)", "species": "Dog", "age_months": 30.0, "is_mixed_breed": True, "is_stray": True, "condition": "Normal"},
        {"label": "Juvenile cat — mixed, stray intake (illustrative)", "species": "Cat", "age_months": 8.0, "is_mixed_breed": True, "is_stray": True, "condition": "Normal"},
        {"label": "Senior dog — mixed, injured (illustrative)", "species": "Dog", "age_months": 96.0, "is_mixed_breed": True, "is_stray": True, "condition": "Injured"},
    ]
    daily_cost_example = 25.0  # RM/day, operator-supplied hypothetical illustration
    examples = []
    for p in profiles:
        row = {c: None for c in ep.columns.tolist()}
        row.update({
            "animal_type": p["species"], "age_months": p["age_months"], "breed": "Mix" if p["is_mixed_breed"] else "Domestic Shorthair",
            "sex_upon_intake": "Intact Male" if p["species"] == "Dog" else "Intact Female", "intake_type": "Stray" if p["is_stray"] else "Owner Surrender",
            "intake_condition": p["condition"], "has_name": 1, "intake_year": 2021, "event_code": 0, "event_week": 0, "last_week": 0,
            "age_bucket": age_bucket(pd.Series([p["age_months"]])).iloc[0], "los_days": 0.0, "episode_num": 1,
        })
        edf = pd.DataFrame([row])
        probs = model_curves(edf)
        print("[runway] profile probs", p["label"], np.round(probs[0], 3).tolist())
        cif, Sstart = predicted_cif_from_probs(probs[0])
        base = baseline_curves(edf)
        b_cif = base["species_age"][0][0]; b_S = base["species_age"][1][0]
        expected_days = float(7.0 * Sstart[:12].sum())
        b_expected_days = float(7.0 * b_S[:12].sum())
        # Quantiles of time to any exit from survival S_start (week index k: survived start of week k)
        cum_exit = cif[:, 1:].sum(axis=1)
        def quantile_days(q):
            for k in range(HORIZON_WEEKS):
                if cum_exit[k] >= q:
                    return 7 * (k + 1)
            return 84
        q50, q80 = quantile_days(0.5), quantile_days(0.8)
        examples.append({
            **p, "horizon_label": "weeks 0-11 (approx 84 days)",
            "probability_adopted_by": {f"day_{7*h}": round(float(cif[h-1,1]), 4) for h in (4,8,12)},
            "probability_transfer_by_84d": round(float(cif[11,2]), 4),
            "probability_rto_by_84d": round(float(cif[11,3]), 4),
            "probability_euth_or_other_by_84d": round(float(cif[11,4]), 4),
            "probability_still_in_care_at_84d": round(float((1.0 - cif[11, 1:].sum())), 4),
            "expected_days_in_care_84d_window": round(expected_days, 1),
            "baseline_species_age_expected_days": round(b_expected_days, 1),
            "median_days_to_exit": int(q50), "80th_percentile_days_to_exit": int(q80),
            "illustrative_daily_care_cost_myr": daily_cost_example,
            "expected_cost_to_exit_myr": round(expected_days * daily_cost_example, 2),
            "80pct_buffer_target_cost_myr": round(q80 * daily_cost_example, 2),
            "target_note": "Illustrative operator-supplied daily cost; 80th-percentile time-to-exit is a buffer target, not a guarantee.",
        })

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "PHASE6A-B care runway and fundraising target planning",
        "evidence_type": "derived (models) + observed (evaluation) + hypothetical (cost example)",
        "data": {
            "source": "City of Austin Animal Center intakes/outcomes (public domain)",
            "intake_sha256": sha256_file(DATA / "aac_intakes_2013_2025.csv"),
            "outcome_sha256": sha256_file(DATA / "aac_outcomes_2013_2025.csv"),
            "episode_audit": audit,
            "protocol": "Reuse Phase 2B Austin freeze: fit intake_year < 2020; evaluate forward 2021-2022 and unseen animals; 2023-2025 excluded (previously frozen holdout, not used or tuned on). Horizon: weekly competing-risks bins 0..11 (~84 days).",
        },
        "cohorts": {"fit_episodes": int(len(fit)), "fit_weekly_rows": int(len(X_train)), "forward_episodes_complete84": int(len(forward)), "unseen_episodes_complete84": int(len(unseen))},
        "model": {"name": "discrete-time weekly multiclass competing-risks LightGBM", "features": feature_cols + ["week"], "classes": {"0": "no event", **EVENT_LABELS}, "hyperparameters": {"n_estimators": 120, "num_leaves": 15, "learning_rate": 0.06, "min_child_samples": 200, "random_state": 42}, "causal_claim": "none"},
        "baselines": {"baseline_overall": "Aalen-Johansen weekly hazards from fit cohort (one curve for all)", "baseline_species_age": "Aalen-Johansen weekly hazards by species x age band from fit cohort"},
        "evaluation": {"forward_2021_2022": forward_eval, "unseen_animals_2021_2022": unseen_eval}, "profile_subgroup_sanity": subgroup_check,
        "representative_examples": examples,
        "limitations": [
            "City of Austin municipal open-admission shelter; not Malaysian rescuer/shelter care duration.",
            "Weekly discrete-time discretisation; expected days and quantiles are approximate and truncated at 84 days.",
            "Competing exits include transfer, return-to-owner and euthanasia; they are not equivalent to adoption or welfare outcomes.",
            "2021-2022 evaluation cohorts were visible to earlier development fits; no prospective untouched external test; 2023-2025 held out and not used.",
            "Operator daily care cost is illustrative and operator-supplied; not validated Malaysian cost evidence.",
            "Model is planning support only; it must not set eligibility, priority or funding automatically.",
        ],
        "runtime_seconds": round(time.time() - t0, 1),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(f"[runway] wrote {OUT} in {report['runtime_seconds']}s")
    for name, ev in (("forward", forward_eval), ("unseen", unseen_eval)):
        d84 = ev["horizons"]["day_84"]["adoption"]
        print(name, "adopt84 Brier/AUROC:", {k: (v["brier"], v["auroc"]) for k, v in d84.items()})
    print("restricted mean days 84:", forward_eval["restricted_mean_days_84"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
