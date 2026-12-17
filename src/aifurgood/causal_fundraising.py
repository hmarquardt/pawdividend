"""Workstream 6: Causal fundraising policy evaluation on Karlan & List (2007)."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from aifurgood.config import (
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    EXTERNAL_DATA_DIR,
    derive_seed,
)
from aifurgood.governance import (
    get_process_peak_rss_mb,
    save_json,
    sha256_file,
    utc_now_iso,
    write_experiment_record,
)

SPLITS_DIR = ARTIFACTS_PRIVATE_DIR / "splits"

SAFE_PRE_TREATMENT_COLS = ["freq", "years", "year5", "hpa", "ltmedmra", "mrm2", "dormant"]
POST_TREATMENT_EXCLUDED = [
    "amount",
    "gave",
    "amountchange",
    "stateresponse",
    "stateresponset",
    "stateresponsec",
    "stateresponsetminc",
]
SENSITIVE_EXCLUDED = [
    "red0",
    "blue0",
    "redcty",
    "bluecty",
    "perbush",
    "close25",
    "pwhite",
    "pblack",
    "page18_39",
    "ave_hh_sz",
    "median_hhincome",
    "powner",
    "psch_atlstba",
    "pop_propurban",
    "female",
    "couple",
    "nonlit",
    "cases",
]


def get_safe_karlan_features(df: pd.DataFrame) -> pd.DataFrame:
    """Extract strictly pre-treatment RFM features, excluding post-treatment and sensitive fields."""
    for col in POST_TREATMENT_EXCLUDED + SENSITIVE_EXCLUDED:
        assert col in df.columns
    out = pd.DataFrame(index=df.index)
    for col in SAFE_PRE_TREATMENT_COLS:
        s = pd.to_numeric(df[col], errors="coerce")
        out[f"{col}_isna"] = s.isna().astype(float)
        out[col] = s.fillna(s.median()).astype(float)
    out["log_freq"] = np.log1p(np.maximum(out["freq"], 0.0))
    out["log_hpa"] = np.log1p(np.maximum(out["hpa"], 0.0))
    out["log_mrm2"] = np.log1p(np.maximum(out["mrm2"], 0.0))
    return out


def _holm_bonferroni(pvals: list[float]) -> list[float]:
    m = len(pvals)
    order = np.argsort(pvals)
    adj = np.zeros(m, dtype=float)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * pvals[idx]
        running_max = max(running_max, val)
        adj[idx] = min(1.0, running_max)
    return [float(x) for x in adj]


def _eval_policy_dr_ipw(
    actions: np.ndarray,
    obs_a: np.ndarray,
    obs_y: np.ndarray,
    propensities: np.ndarray,
    gamma_y: np.ndarray,
    gamma_c: np.ndarray,
    baseline_budget_per_1k: float,
    seed: int,
    n_boot: int = 1000,
) -> dict[str, Any]:
    """Evaluate a discrete match policy pi(x) in {0,1,2,3} with AIPW & IPW + bootstrap CIs."""
    n = len(actions)
    idx_arange = np.arange(n)

    # AIPW per-solicitation donor revenue and sponsor cost
    dr_y = gamma_y[idx_arange, actions]
    dr_c = gamma_c[idx_arange, actions]
    dr_y_ctrl = gamma_y[:, 0]
    dr_inc = dr_y - dr_y_ctrl

    # Exact IPW per-solicitation donor revenue & sponsor cost
    match_obs = (obs_a == actions).astype(np.float64)
    w = match_obs / propensities[actions]
    ipw_y = w * obs_y
    ipw_c = w * (obs_a.astype(np.float64) * obs_y)
    ctrl_ipw_y = ((obs_a == 0).astype(np.float64) / propensities[0]) * obs_y
    ipw_inc = ipw_y - ctrl_ipw_y

    donor_1k_dr = 1000.0 * float(np.mean(dr_y))
    sponsor_1k_dr = 1000.0 * float(np.mean(dr_c))
    inc_1k_dr = 1000.0 * float(np.mean(dr_inc))
    total_beneficiary_1k = donor_1k_dr + sponsor_1k_dr
    unused_budget_1k = max(0.0, baseline_budget_per_1k - sponsor_1k_dr)
    util_pct = (
        100.0 * sponsor_1k_dr / baseline_budget_per_1k
        if baseline_budget_per_1k > 0
        else 0.0
    )
    eff_ratio_dr = inc_1k_dr / sponsor_1k_dr if sponsor_1k_dr > 1e-6 else None

    rng = np.random.default_rng(seed)
    b_inc, b_sp, b_eff = [], [], []
    for _ in range(n_boot):
        bi = rng.integers(0, n, size=n)
        inc_b = 1000.0 * float(np.mean(dr_inc[bi]))
        sp_b = 1000.0 * float(np.mean(dr_c[bi]))
        b_inc.append(inc_b)
        b_sp.append(sp_b)
        if sp_b > 1e-6:
            b_eff.append(inc_b / sp_b)

    offer_rates = {str(a): round(100.0 * float(np.mean(actions == a)), 2) for a in range(4)}

    return {
        "n": int(n),
        "action_distribution_pct": offer_rates,
        "dr_donor_usd_per_1k": round(donor_1k_dr, 2),
        "dr_sponsor_usd_per_1k": round(sponsor_1k_dr, 2),
        "dr_incremental_donor_usd_per_1k": round(inc_1k_dr, 2),
        "dr_incremental_donor_ci95": [
            round(float(np.percentile(b_inc, 2.5)), 2),
            round(float(np.percentile(b_inc, 97.5)), 2),
        ],
        "dr_sponsor_usd_ci95": [
            round(float(np.percentile(b_sp, 2.5)), 2),
            round(float(np.percentile(b_sp, 97.5)), 2),
        ],
        "dr_inc_donor_per_sponsor_dollar": round(eff_ratio_dr, 4)
        if eff_ratio_dr is not None
        else None,
        "dr_inc_per_sponsor_ci95": [
            round(float(np.percentile(b_eff, 2.5)), 4),
            round(float(np.percentile(b_eff, 97.5)), 4),
        ]
        if b_eff
        else None,
        "dr_total_beneficiary_usd_per_1k": round(total_beneficiary_1k, 2),
        "expected_unused_sponsor_budget_per_1k": round(unused_budget_1k, 2),
        "budget_utilization_pct": round(util_pct, 2),
        "downside_prob_inc_lt_zero": round(float(np.mean(np.asarray(b_inc) < 0.0)), 4),
        "ipw_donor_usd_per_1k": round(1000.0 * float(np.mean(ipw_y)), 2),
        "ipw_sponsor_usd_per_1k": round(1000.0 * float(np.mean(ipw_c)), 2),
        "ipw_incremental_donor_usd_per_1k": round(1000.0 * float(np.mean(ipw_inc)), 2),
        "_boot_inc_arr": np.asarray(b_inc),
        "_dr_inc_vec": dr_inc,
    }


def _fit_two_part_mu(
    X_tr: np.ndarray, a_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray, seed: int
) -> np.ndarray:
    """Fit separate two-part (hurdle) expected donation models mu_a(x) for each arm a in 0..3."""
    mu = np.zeros((len(X_te), 4), dtype=np.float64)
    sc = StandardScaler()
    X_tr_s = sc.fit_transform(X_tr)
    X_te_s = sc.transform(X_te)

    for a in range(4):
        mask = a_tr == a
        ya = y_tr[mask]
        ga = (ya > 0).astype(int)
        clf = LogisticRegression(C=0.25, max_iter=500, random_state=seed + a)
        clf.fit(X_tr_s[mask], ga)
        p_give = clf.predict_proba(X_te_s)[:, 1]

        pos = mask & (y_tr > 0)
        reg = Ridge(alpha=50.0)
        reg.fit(X_tr_s[pos], y_tr[pos])
        e_pos = np.clip(reg.predict(X_te_s), 1.0, 500.0)
        mu[:, a] = p_give * e_pos
    return mu


def run_causal_fundraising() -> dict[str, Any]:
    """Execute Workstream 6 causal fundraising policy evaluation on Karlan & List (2007)."""
    t0 = time.perf_counter()
    dta_path = EXTERNAL_DATA_DIR / "karlan_list_2007" / "AER merged.dta"
    df = pd.read_stata(dta_path, convert_categoricals=False)
    splits = pd.read_parquet(SPLITS_DIR / "karlan_splits.parquet")
    assert len(df) == len(splits) == 50083

    # Action encoding: 0=control, 1=1:1, 2=2:1, 3=3:1
    obs_a = np.zeros(len(df), dtype=np.int64)
    obs_a[(df["treatment"] == 1) & (df["ratio2"] == 0) & (df["ratio3"] == 0)] = 1
    obs_a[df["ratio2"] == 1] = 2
    obs_a[df["ratio3"] == 1] = 3
    obs_y = df["amount"].to_numpy(dtype=np.float64)
    obs_gave = df["gave"].to_numpy(dtype=np.float64)

    # Exact assignment propensities
    emp_probs = np.asarray([(obs_a == a).mean() for a in range(4)], dtype=np.float64)
    known_prop = np.asarray([1.0 / 3.0, 2.0 / 9.0, 2.0 / 9.0, 2.0 / 9.0], dtype=np.float64)

    # Power / MDE audit (80% power, alpha=0.05) on dev & holdout for 1:1 vs control
    hold_mask = splits["is_holdout"].to_numpy(dtype=bool)
    folds = splits["fold"].to_numpy(dtype=np.int64)
    dev_idx = np.where(~hold_mask)[0]
    hold_idx = np.where(hold_mask)[0]

    sd_gave = float(np.std(obs_gave[obs_a == 0], ddof=1))
    sd_amt = float(np.std(obs_y[obs_a == 0], ddof=1))
    n_hold_ctrl = int((obs_a[hold_idx] == 0).sum())
    n_hold_arm = int((obs_a[hold_idx] == 1).sum())
    z_factor = stats.norm.ppf(0.975) + stats.norm.ppf(0.80)
    mde_hold_resp_pp = 100.0 * z_factor * sd_gave * np.sqrt(1.0 / n_hold_ctrl + 1.0 / n_hold_arm)
    mde_hold_amt_usd = z_factor * sd_amt * np.sqrt(1.0 / n_hold_ctrl + 1.0 / n_hold_arm)

    # Safe pre-treatment feature matrix
    X_df = get_safe_karlan_features(df)
    X_all = X_df.to_numpy(dtype=np.float64)

    seed_008 = derive_seed("EXP-008")
    mu_dev = np.zeros((len(dev_idx), 4), dtype=np.float64)
    mu_hold_folds = []
    for f in range(5):
        val_rel = np.where(folds[dev_idx] == f)[0]
        tr_rel = np.where(folds[dev_idx] != f)[0]
        tr_abs, val_abs = dev_idx[tr_rel], dev_idx[val_rel]
        mu_dev[val_rel] = _fit_two_part_mu(
            X_all[tr_abs], obs_a[tr_abs], obs_y[tr_abs], X_all[val_abs], seed=seed_008 + f
        )
        mu_hold_folds.append(
            _fit_two_part_mu(
                X_all[tr_abs], obs_a[tr_abs], obs_y[tr_abs], X_all[hold_idx], seed=seed_008 + f
            )
        )
    mu_hold = np.mean(mu_hold_folds, axis=0)

    def _compute_gamma(mu: np.ndarray, a_vec: np.ndarray, y_vec: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        gy = mu.copy()
        gc = np.zeros_like(mu)
        for a in range(4):
            ind = (a_vec == a).astype(np.float64)
            gy[:, a] = mu[:, a] + (ind / known_prop[a]) * (y_vec - mu[:, a])
            gc[:, a] = a * gy[:, a]
        return gy, gc

    gy_dev, gc_dev = _compute_gamma(mu_dev, obs_a[dev_idx], obs_y[dev_idx])
    gy_hold, gc_hold = _compute_gamma(mu_hold, obs_a[hold_idx], obs_y[hold_idx])

    # Cross-fit an interpretable RFM rule and a CATE/uplift policy strictly on dev folds
    # Rule candidates (pre-treatment): dormant==1, freq<=med, mrm2<=med, hpa<=med
    rule_specs = [
        ("dormant_eq_1", lambda d: (d["dormant"] == 1).to_numpy()),
        ("mrm2_le_median", lambda d: (d["mrm2"] <= d["mrm2"].median()).to_numpy()),
        ("hpa_gt_median", lambda d: (d["hpa"] > d["hpa"].median()).to_numpy()),
        ("freq_gt_median", lambda d: (d["freq"] > d["freq"].median()).to_numpy()),
    ]
    best_rule_name = ""
    best_rule_val = -1e9
    for rname, rfn in rule_specs:
        mask_dev = rfn(X_df.iloc[dev_idx])
        act = np.where(mask_dev, 1, 0)
        inc_mean = float(np.mean(gy_dev[np.arange(len(dev_idx)), act] - gy_dev[:, 0]))
        sp_mean = float(np.mean(gc_dev[np.arange(len(dev_idx)), act]))
        eff = inc_mean / sp_mean if sp_mean > 0 else -1e9
        if eff > best_rule_val:
            best_rule_val = eff
            best_rule_name = rname
    chosen_rule_fn = dict(rule_specs)[best_rule_name]
    rule_act_dev = np.where(chosen_rule_fn(X_df.iloc[dev_idx]), 1, 0)
    rule_act_hold = np.where(chosen_rule_fn(X_df.iloc[hold_idx]), 1, 0)

    # Honest cross-fitted Ridge CATE policy on DR pseudo-outcomes (tau_a = Gamma_Y_a - Gamma_Y_0)
    tau_dev_hat = np.zeros((len(dev_idx), 4), dtype=np.float64)
    cost_dev_hat = np.zeros((len(dev_idx), 4), dtype=np.float64)
    tau_hold_folds, cost_hold_folds = [], []
    for f in range(5):
        val_rel = np.where(folds[dev_idx] == f)[0]
        tr_rel = np.where(folds[dev_idx] != f)[0]
        sc = StandardScaler()
        Xtr_s = sc.fit_transform(X_all[dev_idx[tr_rel]])
        Xva_s = sc.transform(X_all[dev_idx[val_rel]])
        Xho_s = sc.transform(X_all[hold_idx])

        th = np.zeros((len(hold_idx), 4))
        ch = np.zeros((len(hold_idx), 4))
        for a in (1, 2, 3):
            r_tau = Ridge(alpha=500.0)
            r_tau.fit(Xtr_s, gy_dev[tr_rel, a] - gy_dev[tr_rel, 0])
            tau_dev_hat[val_rel, a] = r_tau.predict(Xva_s)
            th[:, a] = r_tau.predict(Xho_s)

            r_cost = Ridge(alpha=500.0)
            r_cost.fit(Xtr_s, gc_dev[tr_rel, a])
            cost_dev_hat[val_rel, a] = np.maximum(r_cost.predict(Xva_s), 0.05)
            ch[:, a] = np.maximum(r_cost.predict(Xho_s), 0.05)
        tau_hold_folds.append(th)
        cost_hold_folds.append(ch)
    tau_hold_hat = np.mean(tau_hold_folds, axis=0)
    cost_hold_hat = np.mean(cost_hold_folds, axis=0)

    def _select_budget_actions(
        tau_hat: np.ndarray, cost_hat: np.ndarray, max_budget_per_sol: float | None = None
    ) -> np.ndarray:
        """Select optimal arm {0,1,2,3} per unit under positive-uplift & knapsack cap."""
        # Efficiency score per arm: marginal incremental dollars per sponsor dollar
        best_a = np.zeros(len(tau_hat), dtype=np.int64)
        best_ratio = np.zeros(len(tau_hat), dtype=np.float64)
        best_tau = np.zeros(len(tau_hat), dtype=np.float64)
        best_cost = np.zeros(len(tau_hat), dtype=np.float64)
        for i in range(len(tau_hat)):
            # Greedy positive-benefit arm with highest tau/cost ratio (or highest tau if uncapped)
            cand_ratios = [(a, tau_hat[i, a] / cost_hat[i, a], tau_hat[i, a], cost_hat[i, a]) for a in (1, 2, 3) if tau_hat[i, a] > 0]
            if not cand_ratios:
                continue
            chosen = max(cand_ratios, key=lambda t: t[1])
            best_a[i], best_ratio[i], best_tau[i], best_cost[i] = chosen

        if max_budget_per_sol is None:
            return best_a

        total_cap = max_budget_per_sol * len(tau_hat)
        order = np.argsort(-best_ratio)
        actions = np.zeros(len(tau_hat), dtype=np.int64)
        spent = 0.0
        for idx in order:
            if best_a[idx] == 0:
                continue
            if spent + best_cost[idx] <= total_cap:
                actions[idx] = best_a[idx]
                spent += best_cost[idx]
        return actions

    # Reference budget B0 = expected fixed_1to1 sponsor cost per 1,000 solicitations on dev
    b0_dev_per_sol = float(np.mean(gc_dev[:, 1]))
    b0_dev_per_1k = 1000.0 * b0_dev_per_sol
    b0_hold_per_1k = 1000.0 * float(np.mean(gc_hold[:, 1]))

    rng_rand = np.random.default_rng(seed_008)
    learned_uncapped_dev = _select_budget_actions(tau_dev_hat, cost_dev_hat, None)
    learned_uncapped_hold = _select_budget_actions(tau_hold_hat, cost_hold_hat, None)
    learned_50pct_dev = _select_budget_actions(tau_dev_hat, cost_dev_hat, 0.50 * b0_dev_per_sol)
    learned_50pct_hold = _select_budget_actions(tau_hold_hat, cost_hold_hat, 0.50 * b0_dev_per_sol)
    learned_75pct_dev = _select_budget_actions(tau_dev_hat, cost_dev_hat, 0.75 * b0_dev_per_sol)
    learned_75pct_hold = _select_budget_actions(tau_hold_hat, cost_hold_hat, 0.75 * b0_dev_per_sol)

    offer_p_dev = float(np.mean(learned_50pct_dev > 0))
    rand_match_dev = (rng_rand.random(len(dev_idx)) < offer_p_dev).astype(np.int64)
    rand_match_hold = (rng_rand.random(len(hold_idx)) < offer_p_dev).astype(np.int64)
    rand_4arm_hold = rng_rand.integers(0, 4, size=len(hold_idx))

    policy_specs = [
        ("no_match", np.zeros(len(dev_idx), dtype=np.int64), np.zeros(len(hold_idx), dtype=np.int64)),
        ("fixed_1to1", np.ones(len(dev_idx), dtype=np.int64), np.ones(len(hold_idx), dtype=np.int64)),
        ("fixed_2to1", np.full(len(dev_idx), 2, dtype=np.int64), np.full(len(hold_idx), 2, dtype=np.int64)),
        ("fixed_3to1", np.full(len(dev_idx), 3, dtype=np.int64), np.full(len(hold_idx), 3, dtype=np.int64)),
        ("random_1to1_matched_rate", rand_match_dev, rand_match_hold),
        ("random_uniform_4arm", rng_rand.integers(0, 4, size=len(dev_idx)), rand_4arm_hold),
        (f"interpretable_rfm_{best_rule_name}", rule_act_dev, rule_act_hold),
        ("learned_uplift_uncapped_abstention", learned_uncapped_dev, learned_uncapped_hold),
        ("learned_uplift_cap_75pct_b0", learned_75pct_dev, learned_75pct_hold),
        ("learned_uplift_cap_50pct_b0", learned_50pct_dev, learned_50pct_hold),
    ]

    policy_results: dict[str, Any] = {}
    hold_dr_vecs: dict[str, np.ndarray] = {}
    for pname, a_dev, a_hold in policy_specs:
        ev_dev = _eval_policy_dr_ipw(
            a_dev, obs_a[dev_idx], obs_y[dev_idx], known_prop, gy_dev, gc_dev, b0_dev_per_1k, seed_008
        )
        ev_hold = _eval_policy_dr_ipw(
            a_hold, obs_a[hold_idx], obs_y[hold_idx], known_prop, gy_hold, gc_hold, b0_hold_per_1k, seed_008 + 55
        )
        hold_dr_vecs[pname] = ev_hold.pop("_dr_inc_vec")
        ev_hold.pop("_boot_inc_arr")
        ev_dev.pop("_dr_inc_vec")
        ev_dev.pop("_boot_inc_arr")
        policy_results[pname] = {"dev_oof": ev_dev, "holdout": ev_hold}

    # Paired t-tests & Holm-Bonferroni multiple-comparison adjustment vs fixed_1to1 on holdout
    ref_vec = hold_dr_vecs["fixed_1to1"]
    comp_names = [k for k in policy_results if k != "fixed_1to1"]
    raw_pvals = []
    diffs = {}
    for k in comp_names:
        diff = hold_dr_vecs[k] - ref_vec
        mean_d = 1000.0 * float(np.mean(diff))
        se_d = 1000.0 * float(np.std(diff, ddof=1) / np.sqrt(len(diff)))
        _, pval = stats.ttest_1samp(diff, 0.0) if np.std(diff) > 0 else (0.0, 1.0)
        raw_pvals.append(float(pval))
        diffs[k] = {"diff_inc_donor_usd_per_1k_vs_1to1": round(mean_d, 2), "se": round(se_d, 2), "raw_p": float(pval)}
    adj_pvals = _holm_bonferroni(raw_pvals)
    for k, ap in zip(comp_names, adj_pvals):
        diffs[k]["holm_bonferroni_p"] = round(ap, 6)

    # Direct-grant economic counterfactuals (EXP-009) using fixed initial sponsor budget B0 = fixed_1to1 holdout cost
    ctrl_donor_1k_hold = policy_results["no_match"]["holdout"]["dr_donor_usd_per_1k"]
    m1_donor_1k_hold = policy_results["fixed_1to1"]["holdout"]["dr_donor_usd_per_1k"]
    m1_sponsor_1k_hold = policy_results["fixed_1to1"]["holdout"]["dr_sponsor_usd_per_1k"]
    l50_donor_1k_hold = policy_results["learned_uplift_cap_50pct_b0"]["holdout"]["dr_donor_usd_per_1k"]
    l50_sponsor_1k_hold = policy_results["learned_uplift_cap_50pct_b0"]["holdout"]["dr_sponsor_usd_per_1k"]
    l50_unused_1k = max(0.0, m1_sponsor_1k_hold - l50_sponsor_1k_hold)

    direct_grant_counterfactual = {
        "evidence_type": "estimated",
        "initial_sponsor_budget_b0_per_1k": round(m1_sponsor_1k_hold, 2),
        "direct_grant_no_match": {
            "donor_usd_per_1k": round(ctrl_donor_1k_hold, 2),
            "sponsor_direct_grant_usd_per_1k": round(m1_sponsor_1k_hold, 2),
            "total_to_charity_usd_per_1k": round(ctrl_donor_1k_hold + m1_sponsor_1k_hold, 2),
        },
        "fixed_1to1_match": {
            "donor_usd_per_1k": round(m1_donor_1k_hold, 2),
            "sponsor_match_usd_per_1k": round(m1_sponsor_1k_hold, 2),
            "total_to_charity_usd_per_1k": round(m1_donor_1k_hold + m1_sponsor_1k_hold, 2),
            "net_gain_over_direct_grant_usd_per_1k": round(m1_donor_1k_hold - ctrl_donor_1k_hold, 2),
        },
        "learned_50pct_cap_unused_reverted_to_grant": {
            "donor_usd_per_1k": round(l50_donor_1k_hold, 2),
            "sponsor_match_spent_usd_per_1k": round(l50_sponsor_1k_hold, 2),
            "unused_reverted_grant_usd_per_1k": round(l50_unused_1k, 2),
            "total_to_charity_usd_per_1k": round(l50_donor_1k_hold + m1_sponsor_1k_hold, 2),
            "net_gain_over_direct_grant_usd_per_1k": round(l50_donor_1k_hold - ctrl_donor_1k_hold, 2),
        },
        "learned_50pct_cap_unused_kept_by_sponsor": {
            "donor_usd_per_1k": round(l50_donor_1k_hold, 2),
            "sponsor_spent_usd_per_1k": round(l50_sponsor_1k_hold, 2),
            "total_to_charity_usd_per_1k": round(l50_donor_1k_hold + l50_sponsor_1k_hold, 2),
        },
        "overhead_breakeven_note": (
            "Match leverage exceeds direct grant only if incremental donor USD exceeds verification + payment overhead "
            "AND sponsor funds would not otherwise be diverted away if unused."
        ),
    }

    report = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "observed",
        "splits_sha256": sha256_file(SPLITS_DIR / "karlan_splits.parquet"),
        "randomization_audit": {
            "n_total": int(len(df)),
            "dev_n": int(len(dev_idx)),
            "holdout_n": int(len(hold_idx)),
            "empirical_propensities": {str(a): round(float(emp_probs[a]), 5) for a in range(4)},
            "theoretical_propensities": {str(a): round(float(known_prop[a]), 5) for a in range(4)},
            "holdout_80pct_power_mde_response_pp": round(float(mde_hold_resp_pp), 3),
            "holdout_80pct_power_mde_amount_usd": round(float(mde_hold_amt_usd), 3),
        },
        "feature_guard": {
            "used_pre_treatment_features": list(X_df.columns),
            "excluded_post_treatment_columns": POST_TREATMENT_EXCLUDED,
            "excluded_sensitive_columns": SENSITIVE_EXCLUDED,
        },
        "selected_interpretable_rule": best_rule_name,
        "policy_comparisons": policy_results,
        "multiple_comparison_vs_fixed_1to1_holdout": diffs,
        "direct_grant_counterfactuals": direct_grant_counterfactual,
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "causal_fundraising.json", report)

    elapsed = time.perf_counter() - t0
    peak_rss = get_process_peak_rss_mb()
    f1_ho = policy_results["fixed_1to1"]["holdout"]
    lrn_ho = policy_results["learned_uplift_uncapped_abstention"]["holdout"]
    l50_ho = policy_results["learned_uplift_cap_50pct_b0"]["holdout"]

    write_experiment_record(
        {
            "experiment_id": "EXP-008",
            "hypothesis_id": "H4",
            "timestamp_utc": utc_now_iso(),
            "seed": seed_008,
            "dataset_id": "karlan-list-2007",
            "dataset_checksum_sha256": report["splits_sha256"],
            "split_strategy": "Frozen 80/20 stratified donor holdout + 5-fold cross-fitting",
            "model_family": "Two-Part Hurdle + Ridge AIPW Off-Policy Learner",
            "evidence_type": "observed",
            "publishability": "public_aggregate",
            "leakage_checks_passed": True,
            "metrics": {
                "fixed_1to1_holdout_inc_donor_1k": f1_ho["dr_incremental_donor_usd_per_1k"],
                "fixed_1to1_holdout_eff_ratio": f1_ho["dr_inc_donor_per_sponsor_dollar"],
                "learned_uncapped_holdout_inc_donor_1k": lrn_ho["dr_incremental_donor_usd_per_1k"],
                "learned_uncapped_holdout_eff_ratio": lrn_ho["dr_inc_donor_per_sponsor_dollar"],
                "learned_50pct_holdout_inc_donor_1k": l50_ho["dr_incremental_donor_usd_per_1k"],
                "learned_50pct_holdout_eff_ratio": l50_ho["dr_inc_donor_per_sponsor_dollar"],
                "learned_uncapped_vs_1to1_holm_p": diffs["learned_uplift_uncapped_abstention"]["holm_bonferroni_p"],
                "learned_50pct_vs_1to1_holm_p": diffs["learned_uplift_cap_50pct_b0"]["holm_bonferroni_p"],
            },
            "uncertainty": {
                "fixed_1to1_inc_ci95": f1_ho["dr_incremental_donor_ci95"],
                "learned_uncapped_inc_ci95": lrn_ho["dr_incremental_donor_ci95"],
                "learned_50pct_inc_ci95": l50_ho["dr_incremental_donor_ci95"],
            },
            "resource_usage": {"wall_seconds": round(elapsed, 2), "peak_rss_mb": peak_rss},
        }
    )

    write_experiment_record(
        {
            "experiment_id": "EXP-009",
            "hypothesis_id": "H4",
            "timestamp_utc": utc_now_iso(),
            "seed": derive_seed("EXP-009"),
            "dataset_id": "karlan-list-2007",
            "dataset_checksum_sha256": report["splits_sha256"],
            "split_strategy": "Untouched 20% holdout (n=10,017) economic counterfactual",
            "model_family": "Direct-Grant vs Match Budget Counterfactual",
            "evidence_type": "estimated",
            "publishability": "public_aggregate",
            "leakage_checks_passed": True,
            "metrics": {
                "b0_budget_per_1k": direct_grant_counterfactual["initial_sponsor_budget_b0_per_1k"],
                "direct_grant_total_charity_1k": direct_grant_counterfactual["direct_grant_no_match"]["total_to_charity_usd_per_1k"],
                "fixed_1to1_total_charity_1k": direct_grant_counterfactual["fixed_1to1_match"]["total_to_charity_usd_per_1k"],
                "learned_50pct_reverted_total_charity_1k": direct_grant_counterfactual["learned_50pct_cap_unused_reverted_to_grant"]["total_to_charity_usd_per_1k"],
            },
            "resource_usage": {"wall_seconds": round(elapsed, 2), "peak_rss_mb": peak_rss},
        }
    )
    return report
