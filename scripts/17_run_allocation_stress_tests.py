"""Workstream 8: Independent 5-regime allocation stress test (never touches Phase 0B holdouts)."""

from __future__ import annotations

import json

from aifurgood.config import ARTIFACTS_PUBLIC_DIR
from aifurgood.governance import save_json, utc_now_iso
from pawdividend.allocation_research import (
    compare_all_policies,
    generate_independent_synthetic_cohort,
)

REGIMES = [
    ("regime_1_baseline_correlated", "baseline_correlated", 1.0),
    ("regime_2_heavy_tailed_vet_costs", "heavy_tailed_vet_costs", 1.0),
    ("regime_3_uncorrelated_need_vs_risk", "uncorrelated_need_vs_risk", 1.0),
    ("regime_4_unfavorable_donor_drop_20pct", "baseline_correlated", 0.80),
    ("regime_4b_unfavorable_donor_drop_40pct", "baseline_correlated", 0.60),
    ("regime_5_adversarial_cost_inflation", "adversarial_cost_inflation", 1.0),
]


def main() -> None:
    report: dict[str, object] = {
        "generated_utc": utc_now_iso(),
        "evidence_type": "synthetic",
        "note": (
            "Independent synthetic cohorts generated for Phase 1 sensitivity testing. "
            "Untouched Phase 0B evaluation holdouts were NOT accessed."
        ),
        "regimes": {},
    }
    regimes_out = {}
    for label, regime_key, hybrid_mult in REGIMES:
        cohort = generate_independent_synthetic_cohort(
            n_listings=240, n_rescuers=28, regime=regime_key, seed=20261217
        )
        by_budget = {}
        for bp in (0.20, 0.40, 0.60):
            by_budget[f"budget_{int(bp * 100)}pct"] = compare_all_policies(
                cohort,
                budget_pct=bp,
                pareto_lambda=0.50,
                hybrid_elasticity_multiplier=hybrid_mult,
            )
        regimes_out[label] = by_budget

    report["regimes"] = regimes_out
    out_path = ARTIFACTS_PUBLIC_DIR / "phase1_allocation_stress_tests.json"
    save_json(out_path, report)

    # Print crisp 40% budget summary
    summary_lines = []
    for label, data in regimes_out.items():
        rows = {r["policy"]: r for r in data["budget_40pct"]["policies"]}
        pop = rows["popularity_based"]
        hyb = rows["hybrid_pareto"]
        summary_lines.append(
            f"{label}: pop(risk={pop['high_adoption_risk_coverage_pct']}%, welfare={pop['welfare_need_coverage_pct']}%, all={pop['overall_funding_coverage_pct']}%) "
            f"vs hybrid(risk={hyb['high_adoption_risk_coverage_pct']}%, welfare={hyb['welfare_need_coverage_pct']}%, all={hyb['overall_funding_coverage_pct']}%, gini={hyb['rescuer_gini']})"
        )
    print("\n".join(summary_lines))


if __name__ == "__main__":
    main()
