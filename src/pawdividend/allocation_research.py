"""Workstream 8 & Phase 2B: Canonical allocation policy engine & multi-regime stress testing."""

from __future__ import annotations

from typing import Any

import numpy as np


def gini_coefficient(values: np.ndarray) -> float:
    """Compute exact non-negative Gini index."""
    arr = np.asarray(values, dtype=np.float64)
    if len(arr) == 0 or np.all(arr == 0):
        return 0.0
    arr = np.sort(np.maximum(arr, 0.0))
    n = len(arr)
    idx = np.arange(1, n + 1, dtype=np.float64)
    return float((2.0 * np.sum(idx * arr)) / (n * np.sum(arr)) - (n + 1.0) / n)


def allocate_reversion_grants(
    candidates: list[dict[str, Any]],
    *,
    budget_cents: int,
    policy: str = "documented_welfare_only",
    pareto_lambda: float = 0.0,
    org_equity_penalty: float = 0.08,
) -> list[dict[str, Any]]:
    """Canonical integer-cent allocation routine shared by AccountingLedger and research simulator.

    Each candidate dict requires:
      - ``id`` (str)
      - ``organization_id`` (str)
      - ``remaining_cents`` (int > 0) or ``target_cents`` (int > 0)
      - ``welfare_need_score`` (float)
      - optional ``adoption_difficulty`` (float), ``attention_disparity_index`` (float),
        ``predicted_visual_engagement`` (float), ``arrival_order`` (int)
    """
    rem_pool = max(0, int(budget_cents))
    if rem_pool == 0 or not candidates:
        return []

    items: list[dict[str, Any]] = []
    for idx, c in enumerate(candidates):
        rem_need = int(c.get("remaining_cents", c.get("target_cents", 0)))
        if rem_need <= 0:
            continue
        diff = float(c.get("adoption_difficulty", 0.5))
        vis = float(c.get("predicted_visual_engagement", 35.0))
        vis_norm = max(0.0, min(1.0, vis / 85.0))
        disp = float(
            c.get(
                "attention_disparity_index",
                max(0.0, min(1.0, 0.55 * diff + 0.45 * (1.0 - vis_norm))),
            )
        )
        welfare = float(c.get("welfare_need_score", 0.5))
        if policy == "documented_welfare_only":
            base_score = welfare
        elif policy == "hybrid_pareto":
            base_score = (1.0 - float(pareto_lambda)) * welfare + float(pareto_lambda) * (
                0.55 * diff + 0.45 * disp
            )
        elif policy == "need_weighted":
            base_score = welfare / max(1.0, rem_need / 30_000.0)
        elif policy == "coverage_maximizing":
            base_score = -float(rem_need)
        elif policy == "fcfs":
            base_score = -float(c.get("arrival_order", idx))
        elif policy == "popularity_based":
            base_score = vis
        else:
            raise ValueError(f"Unknown allocation policy: {policy}")

        items.append(
            {
                **c,
                "_remaining": rem_need,
                "_base_score": float(base_score),
            }
        )

    use_org_rotation = policy in {"documented_welfare_only", "hybrid_pareto"}
    org_received: dict[str, int] = {}
    allocations: list[dict[str, Any]] = []

    while rem_pool > 0 and items:
        if use_org_rotation:
            items.sort(
                key=lambda x: (
                    x["_base_score"] - float(org_equity_penalty) * org_received.get(x["organization_id"], 0),
                    x["id"],
                ),
                reverse=True,
            )
        else:
            items.sort(key=lambda x: (x["_base_score"], x["id"]), reverse=True)

        target = items.pop(0)
        grant_amt = min(rem_pool, int(target["_remaining"]))
        if grant_amt <= 0:
            continue
        rem_pool -= grant_amt
        org_id = str(target["organization_id"])
        org_received[org_id] = org_received.get(org_id, 0) + 1
        allocations.append(
            {
                "id": target["id"],
                "organization_id": org_id,
                "grant_cents": int(grant_amt),
                "priority_score": round(float(target["_base_score"]), 4),
                "candidate": target,
            }
        )

    return allocations


def generate_independent_synthetic_cohort(
    n_listings: int = 240,
    n_rescuers: int = 28,
    regime: str = "baseline_correlated",
    seed: int = 20261217,
) -> list[dict[str, Any]]:
    """Generate synthetic cohorts independent of Phase 0B evaluation holdouts for stress testing."""
    rng = np.random.default_rng(seed)
    rescuers = [f"sim_org_{i:02d}" for i in range(n_rescuers)]
    weights = rng.pareto(1.4, size=n_rescuers) + 1.0
    weights /= weights.sum()
    org_choices = rng.choice(rescuers, size=n_listings, p=weights)

    diff = np.clip(rng.beta(2.2, 2.0, size=n_listings), 0.05, 0.96)
    if regime == "independent_visual_shuffled":
        # Visual score completely decoupled from adoption difficulty (SCI-03 sensitivity test)
        visual = np.clip(rng.normal(45.0, 15.0, size=n_listings), 10.0, 95.0)
    else:
        visual = np.clip(58.0 - 24.0 * diff + rng.normal(0.0, 12.0, size=n_listings), 10.0, 95.0)
    uncertainty = np.clip(rng.uniform(0.06, 0.28, size=n_listings), 0.05, 0.45)

    if regime in {"baseline_correlated", "independent_visual_shuffled"}:
        welfare = np.clip(0.35 * diff + rng.beta(2.5, 2.5, size=n_listings) * 0.65, 0.15, 0.99)
        cost_cents = (np.round(rng.lognormal(mean=10.3, sigma=0.45, size=n_listings) / 100.0) * 100).astype(int)
    elif regime == "heavy_tailed_vet_costs":
        welfare = np.clip(rng.beta(2.0, 2.2, size=n_listings), 0.15, 0.99)
        cost_cents = (np.round(np.clip(rng.pareto(1.6, size=n_listings) * 28_000 + 12_000, 10_000, 450_000) / 100.0) * 100).astype(int)
    elif regime == "uncorrelated_need_vs_risk":
        welfare = np.clip(rng.uniform(0.20, 0.98, size=n_listings), 0.15, 0.99)
        cost_cents = (np.round(rng.lognormal(mean=10.4, sigma=0.55, size=n_listings) / 100.0) * 100).astype(int)
    elif regime == "adversarial_cost_inflation":
        welfare = np.clip(rng.beta(2.0, 2.5, size=n_listings), 0.15, 0.99)
        cost_cents = (np.round(rng.lognormal(mean=10.3, sigma=0.45, size=n_listings) / 100.0) * 100).astype(int)
        inflators = (visual > np.percentile(visual, 80)) & (welfare < 0.65)
        cost_cents[inflators] = (cost_cents[inflators] * 2.2).astype(int)
    else:
        welfare = np.clip(0.30 * diff + rng.beta(2.2, 2.2, size=n_listings) * 0.70, 0.15, 0.99)
        cost_cents = (np.round(rng.lognormal(mean=10.3, sigma=0.45, size=n_listings) / 100.0) * 100).astype(int)

    cost_cents = np.maximum(5_000, cost_cents)
    rows: list[dict[str, Any]] = []
    for i in range(n_listings):
        rows.append(
            {
                "id": f"sim_need_{i:03d}",
                "organization_id": str(org_choices[i]),
                "target_cents": int(cost_cents[i]),
                "adoption_difficulty": float(diff[i]),
                "predicted_visual_engagement": float(visual[i]),
                "welfare_need_score": float(welfare[i]),
                "uncertainty_width": float(uncertainty[i]),
                "arrival_order": i,
            }
        )
    return rows


def simulate_policy_allocation(
    items: list[dict[str, Any]],
    *,
    policy: str,
    budget_cents: int,
    pareto_lambda: float = 0.50,
    donor_elasticity_multiplier: float = 1.0,
) -> dict[str, Any]:
    """Allocate integer-cent budget via canonical allocate_reversion_grants with conservation checks."""
    n = len(items)
    if n == 0:
        return {"policy": policy, "error": "empty_cohort"}

    effective_budget = int(round(budget_cents * donor_elasticity_multiplier))
    alloc_list = allocate_reversion_grants(
        items,
        budget_cents=effective_budget,
        policy=policy,
        pareto_lambda=pareto_lambda,
        org_equity_penalty=0.08,
    )
    alloc_by_id = {a["id"]: int(a["grant_cents"]) for a in alloc_list}

    diffs = np.array([it["adoption_difficulty"] for it in items], dtype=np.float64)
    welfares = np.array([it["welfare_need_score"] for it in items], dtype=np.float64)
    costs = np.array([it["target_cents"] for it in items], dtype=np.int64)
    uncs = np.array([it["uncertainty_width"] for it in items], dtype=np.float64)
    allocated = np.array([alloc_by_id.get(it["id"], 0) for it in items], dtype=np.int64)

    high_risk_thr = float(np.percentile(diffs, 75))
    high_welfare_thr = float(np.percentile(welfares, 75))
    high_risk_mask = diffs >= high_risk_thr
    high_welfare_mask = welfares >= high_welfare_thr

    total_allocated = int(np.sum(allocated))
    total_requested = int(np.sum(costs))
    fully_funded = allocated >= costs
    partial_funded = allocated > 0
    partial_only = (allocated > 0) & (allocated < costs)

    org_totals: dict[str, int] = {}
    for idx, it in enumerate(items):
        oid = it["organization_id"]
        org_totals[oid] = org_totals.get(oid, 0) + int(allocated[idx])
    sorted_orgs = sorted(org_totals.values(), reverse=True)
    top3_share = (
        round(100.0 * sum(sorted_orgs[:3]) / max(1, total_allocated), 2)
        if sorted_orgs
        else 0.0
    )

    funded_indices = np.where(partial_funded)[0]
    mean_unc = float(np.mean(uncs[funded_indices])) if len(funded_indices) > 0 else 0.0

    return {
        "policy": policy,
        "budget_cents": int(budget_cents),
        "effective_budget_cents": int(effective_budget),
        "donor_elasticity_multiplier": donor_elasticity_multiplier,
        "allocated_cents": total_allocated,
        "unallocated_cents": int(effective_budget - total_allocated),
        "overspend_cents": max(0, total_allocated - effective_budget),
        "overall_funding_coverage_pct": round(100.0 * total_allocated / max(1, total_requested), 2),
        "beneficiaries_reached": int(np.sum(partial_funded)),
        "beneficiaries_fully_funded": int(np.sum(fully_funded)),
        "beneficiaries_partial_only": int(np.sum(partial_only)),
        "high_adoption_risk_coverage_pct": round(
            100.0 * float(np.sum(allocated[high_risk_mask])) / max(1, int(np.sum(costs[high_risk_mask]))),
            2,
        ),
        "welfare_need_coverage_pct": round(
            100.0 * float(np.sum(allocated[high_welfare_mask])) / max(1, int(np.sum(costs[high_welfare_mask]))),
            2,
        ),
        "rescuer_gini": round(gini_coefficient(np.array(list(org_totals.values()))), 4),
        "top3_org_share_pct": top3_share,
        "mean_funding_per_beneficiary_cents": int(
            round(total_allocated / max(1, int(np.sum(partial_funded))))
        ),
        "mean_model_uncertainty": round(mean_unc, 4),
    }


def compare_all_policies(
    items: list[dict[str, Any]],
    *,
    budget_pct: float = 0.40,
    pareto_lambda: float = 0.50,
    hybrid_elasticity_multiplier: float = 1.0,
) -> dict[str, Any]:
    """Compare allocation mechanisms; separates equal-budget runs from unequal demand stress."""
    total_target = sum(int(it["target_cents"]) for it in items)
    budget_cents = max(1, int(round(total_target * budget_pct)))
    policies = [
        "popularity_based",
        "fcfs",
        "documented_welfare_only",
        "need_weighted",
        "coverage_maximizing",
        "hybrid_pareto",
    ]
    results = []
    for p in policies:
        mult = hybrid_elasticity_multiplier if p == "hybrid_pareto" else 1.0
        results.append(
            simulate_policy_allocation(
                items,
                policy=p,
                budget_cents=budget_cents,
                pareto_lambda=pareto_lambda,
                donor_elasticity_multiplier=mult,
            )
        )
    return {
        "simulated_only": True,
        "equal_budget_comparison": abs(hybrid_elasticity_multiplier - 1.0) < 1e-9,
        "cohort_count": len(items),
        "total_requested_cents": total_target,
        "budget_pct": round(budget_pct, 3),
        "budget_cents": budget_cents,
        "pareto_lambda": round(pareto_lambda, 3),
        "policies": results,
    }
