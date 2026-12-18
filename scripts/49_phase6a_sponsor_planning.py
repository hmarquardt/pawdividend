#!/usr/bin/env python3
"""Phase 6A experiment A: intelligent sponsor campaign planning.

Reuses Karlan & List (2007) donor data, the frozen split, and the safe RFM feature
builder from aifurgood.causal_fundraising. Model fitting/selection uses DEV ONLY.
The previously frozen 20% holdout is used once for a locked evaluation (not tuned on).
Produces expected donor contributions, sponsor pool utilization, shortfall and
uncertainty intervals for direct grant vs capped 1:1 matching with/without consent
reversion, using Monte Carlo campaign forecasts on a sampled audience profile.
All outputs are estimates for historical US direct-mail donors — not Malaysian evidence.
"""
from __future__ import annotations

import json, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from aifurgood.causal_fundraising import get_safe_karlan_features  # noqa: E402
from aifurgood.governance import sha256_file  # noqa: E402

DATA = ROOT / "data" / "external" / "karlan_list_2007" / "AER merged.dta"
SPLIT = ROOT / "artifacts" / "private" / "splits" / "karlan_splits.parquet"
OUT = ROOT / "artifacts" / "public" / "phase6a_sponsor_planning.json"
SEED = 42
CAP_USD = 50.0  # per-gift match cap, illustrative operator choice
POOL_USD = 800.0  # illustrative sponsor pool per 1,000 donors
TARGET_USD = 1500.0  # illustrative campaign need target
N_AUDIENCE = 1000
N_MC = 2000


def encode_arm(df: pd.DataFrame) -> np.ndarray:
    a = np.zeros(len(df), dtype=int)
    a[(df["treatment"] == 1) & (df["ratio2"] == 0) & (df["ratio3"] == 0)] = 1
    a[df["ratio2"] == 1] = 2
    a[df["ratio3"] == 1] = 3
    return a


def fit_arm_models(X: np.ndarray, a: np.ndarray, y: np.ndarray, idx: np.ndarray, arms=(0, 1)):
    sc = StandardScaler().fit(X[idx]); Xs = sc.transform(X[idx])
    out = {"scaler": sc, "arms": {}}
    for arm in arms:
        m = idx[a[idx] == arm]
        ya = y[m]; ga = (ya > 0).astype(int)
        clf = LogisticRegression(C=0.25, max_iter=1000, random_state=SEED + arm)
        clf.fit(Xs[np.isin(idx, m)], ga)
        pos = m[y[m] > 0]
        reg = Ridge(alpha=50.0)
        reg.fit(sc.transform(X[pos]), y[pos])
        pred_pos = np.clip(reg.predict(sc.transform(X[pos])), 1.0, 500.0)
        resid = (y[pos] - pred_pos).astype(float)
        out["arms"][arm] = {"clf": clf, "reg": reg, "resid": resid, "positive_n": int(len(pos))}
    return out


def predict_arm(model: dict, X: np.ndarray, arm: int) -> tuple[np.ndarray, np.ndarray]:
    Xs = model["scaler"].transform(X)
    m = model["arms"][arm]
    p = m["clf"].predict_proba(Xs)[:, 1]
    epos = np.clip(m["reg"].predict(Xs), 1.0, 500.0)
    return p, epos


def fit_baseline_mean(y: np.ndarray, a: np.ndarray, idx: np.ndarray, arms=(0, 1)) -> dict:
    out = {"arms": {}}
    for arm in arms:
        m = idx[a[idx] == arm]
        ya = y[m]
        pos = ya[ya > 0]
        out["arms"][arm] = {
            "p": float((ya > 0).mean()), "epos": float(pos.mean()) if len(pos) else 0.0,
            "resid": (pos - (pos.mean() if len(pos) else 0.0)).astype(float),
        }
    out["overall_mean"] = float(y[idx].mean())
    out["overall_pos"] = y[idx][y[idx] > 0]
    out["overall_p"] = float((y[idx] > 0).mean())
    out["overall_epos"] = float(out["overall_pos"].mean()) if len(out["overall_pos"]) else 0.0
    return out


def individual_metrics(y_true, p_hat, expected, baseline_expected):
    gave = (y_true > 0).astype(int)
    out = {
        "n": int(len(y_true)),
        "give_brier": round(float(brier_score_loss(gave, p_hat)), 4),
        "give_logloss": round(float(log_loss(gave, np.clip(p_hat, 1e-6, 1 - 1e-6))), 4),
        "give_auroc": round(float(roc_auc_score(gave, p_hat)), 4) if len(np.unique(gave)) == 2 else None,
        "expected_amount_mae": round(float(np.mean(np.abs(expected - y_true))), 4),
        "baseline_expected_amount_mae": round(float(np.mean(np.abs(baseline_expected - y_true))), 4),
    }
    return out


def simulate_donations(p: np.ndarray, epos: np.ndarray, resid: np.ndarray, n_mc: int, rng) -> np.ndarray:
    n = len(p)
    give = rng.random((n_mc, n)) < p[None, :]
    ri = rng.integers(0, len(resid), size=(n_mc, n))
    amt = np.where(give, np.clip(epos[None, :] + resid[ri], 1.0, 500.0), 0.0)
    return amt


def summarize(total: np.ndarray, donor: np.ndarray, matched: np.ndarray, unused: np.ndarray, sponsor: np.ndarray, target: float) -> dict:
    short = np.maximum(0.0, target - total)
    return {
        "expected_total_to_charity_usd": round(float(total.mean()), 2),
        "total_ci95_usd": [round(float(np.percentile(total, 2.5)), 2), round(float(np.percentile(total, 97.5)), 2)],
        "expected_donor_contributions_usd": round(float(donor.mean()), 2),
        "donor_contributions_ci95_usd": [round(float(np.percentile(donor, 2.5)), 2), round(float(np.percentile(donor, 97.5)), 2)],
        "expected_sponsor_spend_usd": round(float(sponsor.mean()), 2),
        "expected_matched_usd": round(float(matched.mean()), 2),
        "expected_unused_pool_usd": round(float(unused.mean()), 2),
        "pool_utilization_pct_mean": round(float(100.0 * matched.mean() / POOL_USD), 2),
        "pool_utilization_pct_ci95": [round(float(100.0 * np.percentile(matched, 2.5) / POOL_USD), 2), round(float(100.0 * np.percentile(matched, 97.5) / POOL_USD), 2)],
        "funding_target_usd": target,
        "shortfall_probability": round(float((short > 1e-9).mean()), 4),
        "expected_shortfall_usd": round(float(short.mean()), 2),
        "shortfall_p90_usd": round(float(np.percentile(short, 90)), 2),
        "total_p10_usd": round(float(np.percentile(total, 10)), 2),
        "total_p50_usd": round(float(np.percentile(total, 50)), 2),
        "total_p90_usd": round(float(np.percentile(total, 90)), 2),
    }


def run_planner(model_kind: str, model: dict, audience_X: np.ndarray, rng) -> dict:
    if model_kind == "candidate":
        p_c, epos_c = predict_arm(model, audience_X, 0)
        p_m, epos_m = predict_arm(model, audience_X, 1)
        resid_c = model["arms"][0]["resid"]; resid_m = model["arms"][1]["resid"]
    else:  # baseline_arm_mean
        b = model
        p_c = np.full(len(audience_X), b["arms"][0]["p"]); epos_c = np.full(len(audience_X), b["arms"][0]["epos"]); resid_c = b["arms"][0]["resid"]
        p_m = np.full(len(audience_X), b["arms"][1]["p"]); epos_m = np.full(len(audience_X), b["arms"][1]["epos"]); resid_m = b["arms"][1]["resid"]
    # direct grant: control donor behaviour + full pool as direct grant
    amt_ctrl = simulate_donations(p_c, epos_c, resid_c, N_MC, rng)
    donor_ctrl = amt_ctrl.sum(axis=1)
    zeros = np.zeros(N_MC)
    direct = summarize(donor_ctrl + POOL_USD, donor_ctrl, zeros, zeros, np.full(N_MC, POOL_USD), TARGET_USD)
    # capped 1:1 match, unused retained by sponsor
    amt_match = simulate_donations(p_m, epos_m, resid_m, N_MC, rng)
    donor_match = amt_match.sum(axis=1)
    potential = np.minimum(amt_match, CAP_USD).sum(axis=1)
    matched = np.minimum(potential, POOL_USD)
    unused = POOL_USD - matched
    total_retained = donor_match + matched
    retained = summarize(total_retained, donor_match, matched, unused, matched, TARGET_USD)
    # consent reversion ON: unused pool becomes grants (full pool reaches charity)
    reverted = unused.copy()
    total_rev = donor_match + matched + reverted
    consent_on = summarize(total_rev, donor_match, matched, reverted, np.full(N_MC, POOL_USD), TARGET_USD)
    retained["expected_reversion_grant_usd"] = 0.0
    consent_on["expected_reversion_grant_usd"] = consent_on["expected_unused_pool_usd"]
    direct["expected_reversion_grant_usd"] = 0.0
    return {"model": model_kind, "inputs": {"audience_donors": int(len(audience_X)), "pool_usd": POOL_USD, "cap_usd": CAP_USD, "target_usd": TARGET_USD, "n_mc": N_MC}, "direct_grant": direct, "capped_match_unused_retained": retained, "capped_match_consent_reversion": consent_on}


def main() -> int:
    t0 = time.time()
    df = pd.read_stata(DATA, convert_categoricals=False)
    splits = pd.read_parquet(SPLIT)
    assert len(df) == len(splits) == 50083
    a = encode_arm(df)
    y = df["amount"].to_numpy(dtype=np.float64)
    X_df = get_safe_karlan_features(df)
    X = X_df.to_numpy(dtype=np.float64)
    dev_mask = ~splits["is_holdout"].to_numpy(dtype=bool)
    folds = splits["fold"].to_numpy(dtype=int)
    dev_idx = np.where(dev_mask)[0]; hold_idx = np.where(~dev_mask)[0]

    # --- DEV cross-fitted evaluation (model selection uses DEV only) ---
    oof = np.zeros(len(dev_idx)); p_oof = np.zeros(len(dev_idx)); p_oof_base = np.zeros(len(dev_idx)); oof_base_arm = np.zeros(len(dev_idx))
    # Recompute dev OOF p and baseline p properly
    p_oof = np.zeros(len(dev_idx)); p_oof_base = np.zeros(len(dev_idx))
    for f in range(5):
        va = np.where((folds == f) & dev_mask)[0]
        tr = np.setdiff1d(dev_idx, va)
        m = fit_arm_models(X, a, y, tr, arms=(0, 1))
        b = fit_baseline_mean(y, a, tr, arms=(0, 1))
        for arm in (0, 1):
            sel = va[a[va] == arm]
            if len(sel) == 0: continue
            p, epos = predict_arm(m, X[sel], arm)
            pos_in_va = np.searchsorted(dev_idx, sel)
            p_oof[pos_in_va] = p; p_oof_base[pos_in_va] = b["arms"][arm]["p"]
            oof[pos_in_va] = p * epos
            oof_base_arm[pos_in_va] = b["arms"][arm]["p"] * b["arms"][arm]["epos"]
    dev_metrics = {}
    for arm, lab in ((0, "control"), (1, "fixed_1to1")):
        m = dev_idx[a[dev_idx] == arm]
        rel = np.searchsorted(dev_idx, m)
        dev_metrics[lab] = individual_metrics(y[m], p_oof[rel], oof[rel], oof_base_arm[rel])
    print("[sponsor] dev metrics computed", time.time()-t0)

    # --- Fit final candidate on all DEV; LOCKED evaluation on holdout once ---
    final_model = fit_arm_models(X, a, y, dev_idx, arms=(0, 1))
    final_base = fit_baseline_mean(y, a, dev_idx, arms=(0, 1))
    hold_eval = {}
    for arm, lab in ((0, "control"), (1, "fixed_1to1")):
        sel = hold_idx[a[hold_idx] == arm]
        p, epos = predict_arm(final_model, X[sel], arm)
        exp = p * epos
        exp_base = np.full(len(sel), final_base["arms"][arm]["p"] * final_base["arms"][arm]["epos"])
        p_base = np.full(len(sel), final_base["arms"][arm]["p"])
        im = individual_metrics(y[sel], p, exp, exp_base)
        # aggregate observed CI via bootstrap over donors
        rngb = np.random.default_rng(SEED + arm)
        ys = y[sel]
        boot = np.array([ys[rngb.integers(0, len(ys), len(ys))].mean() * 1000.0 for _ in range(1000)])
        hold_eval[lab] = {
            **im,
            "observed_total_per_1000_usd": round(float(ys.mean() * 1000.0), 2),
            "observed_bootstrap_ci95_per_1000_usd": [round(float(np.percentile(boot, 2.5)), 2), round(float(np.percentile(boot, 97.5)), 2)],
            "candidate_predicted_per_1000_usd": round(float(exp.mean() * 1000.0), 2),
            "baseline_arm_mean_predicted_per_1000_usd": round(float(exp_base.mean() * 1000.0), 2),
        }
    print("[sponsor] holdout evaluation ->", {k: (v['candidate_predicted_per_1000_usd'], v['observed_total_per_1000_usd']) for k, v in hold_eval.items()})

    # --- Campaign planning example on 1,000 holdout donor profiles (pre-treatment features only) ---
    rng = np.random.default_rng(SEED)
    audience_idx = rng.choice(hold_idx, size=N_AUDIENCE, replace=False)
    audience_X = X[audience_idx]
    planner_candidate = run_planner("candidate", final_model, audience_X, np.random.default_rng(SEED + 100))
    planner_baseline = run_planner("baseline_arm_mean", final_base, audience_X, np.random.default_rng(SEED + 101))
    # Also compare direct grant with candidate donor behaviour but no matching; matched pool effects shown above.

    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "experiment": "PHASE6A-A intelligent sponsor campaign planning",
        "evidence_type": "derived (model simulations) + observed (evaluation) + estimated (planner outputs)",
        "data": {
            "source": "Karlan & List (2007) AER merged.dta — randomized direct-mail matching experiment (2005 US donors)",
            "sha256_dta": sha256_file(DATA), "sha256_split": sha256_file(SPLIT),
            "split_protocol": "Frozen 80/20 donor holdout + 5 dev folds (karlan_splits.parquet); model development/selection uses DEV only; holdout evaluated once and not tuned on.",
            "dev_n": int(len(dev_idx)), "holdout_n": int(len(hold_idx)),
        },
        "model": {
            "name": "two-part donor response model (logistic P(give) + Ridge conditional amount on safe pre-treatment RFM features)",
            "features": X_df.columns.tolist(), "arms": ["control", "fixed_1to1"],
            "selection": "Fixed a priori from existing infrastructure; no hyperparameter tuning on holdout.",
        },
        "baselines": {
            "arm_mean": "training fold observed give rate and mean conditional gift per arm (constant per donor)",
            "naive_overall_mean": "overall dev mean gift applied to all donors",
        },
        "dev_cross_fitted_metrics": dev_metrics,
        "locked_holdout_evaluation": hold_eval,
        "planner_examples": {
            "note": "Illustrative simulation on 1,000 sampled holdout donor profiles (pre-treatment features only). Planner inputs are operator-chosen; outputs are model estimates with 95% MC intervals, not observed Malaysian fundraising.",
            "candidate_model": planner_candidate,
            "baseline_arm_mean_model": planner_baseline,
        },
        "limitations": [
            "2005 US direct-mail donor experiment; not Malaysian online animal-welfare donors.",
            "Planner inputs (pool $800, cap $50, target $1,500, 1,000 donors) are illustrative inputs, not validated campaign economics.",
            "Monte Carlo intervals reflect donor-outcome sampling under the model; model-parameter uncertainty is approximated by dev-fold comparisons, not fully propagated.",
            "No causal claim beyond the randomized historical arms; counterfactual direct-grant vs match comparisons depend on assumptions.",
            "Donor-level targeting remains deliberately out of scope; the planner uses audience aggregate profiles and pre-treatment features only.",
            "Matching cap / pool consumption assumes simple sequential cap per gift in an arbitrary donor order; real campaign order effects are not modelled.",
        ],
        "runtime_seconds": round(time.time() - t0, 1),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(f"[sponsor] wrote {OUT} in {report['runtime_seconds']}s")
    for name in ("direct_grant", "capped_match_unused_retained", "capped_match_consent_reversion"):
        d = planner_candidate[name]
        print("candidate", name, "total", d["expected_total_to_charity_usd"], d["total_ci95_usd"], "shortfall_prob", d["shortfall_probability"], "util", d["pool_utilization_pct_mean"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
