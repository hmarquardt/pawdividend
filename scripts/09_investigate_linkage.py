"""CLI script 09: Investigate cross-dataset linkage and observed Pawpularity vs AdoptionSpeed."""

from __future__ import annotations

import time

from aifurgood.linkage import run_linkage_investigation


def main() -> None:
    t0 = time.perf_counter()
    res = run_linkage_investigation(max_workers=6)
    elapsed = time.perf_counter() - t0
    a = res["diagnostic_cohort_a_high_conf"]
    b = res["diagnostic_cohort_b_broad_validated"]
    print(f"Cross-dataset linkage study completed in {elapsed:.2f}s")
    print(f"Tiers: {res['tier_distribution']}")
    print(f"Conflicts: {res['multiplicity_and_conflicts']}")
    print(
        f"Cohort A (n={a['n_listings']}): rho={a['unadjusted']['spearman_rho']} "
        f"(p={a['unadjusted']['spearman_p_value']:.4g}), "
        f"adj_class4_OR={a['adjusted_binary_logit_class4']['odds_ratio_per_1sd']} "
        f"(p={a['adjusted_binary_logit_class4']['p_value']:.4g})"
    )
    print(
        f"Cohort B (n={b['n_listings']}): rho={b['unadjusted']['spearman_rho']} "
        f"(p={b['unadjusted']['spearman_p_value']:.4g}), "
        f"adj_class4_OR={b['adjusted_binary_logit_class4']['odds_ratio_per_1sd']} "
        f"(p={b['adjusted_binary_logit_class4']['p_value']:.4g}), "
        f"adj_ord_p={b['adjusted_ordinal_logit']['p_value']:.4g}, "
        f"adj_haz_p={b['adjusted_discrete_time_hazard']['p_value']:.4g}"
    )


if __name__ == "__main__":
    main()
