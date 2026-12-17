"""CLI script 13: Run causal fundraising policy evaluation on Karlan & List (EXP-008, EXP-009)."""

from __future__ import annotations

import time

from aifurgood.causal_fundraising import run_causal_fundraising


def main() -> None:
    t0 = time.perf_counter()
    res = run_causal_fundraising()
    elapsed = time.perf_counter() - t0
    print(f"Causal fundraising evaluation completed in {elapsed:.2f}s")
    for pname, pv in res["policy_comparisons"].items():
        h = pv["holdout"]
        print(
            f"  {pname:36s} | inc$/1k={h['dr_incremental_donor_usd_per_1k']:7.2f} {h['dr_incremental_donor_ci95']} | "
            f"sp$/1k={h['dr_sponsor_usd_per_1k']:7.2f} | eff={str(h['dr_inc_donor_per_sponsor_dollar']):>6s} | "
            f"downside={h['downside_prob_inc_lt_zero']:.3f}"
        )
    print("Holm-Bonferroni vs fixed_1to1:", {k: v["holm_bonferroni_p"] for k, v in res["multiple_comparison_vs_fixed_1to1_holdout"].items()})


if __name__ == "__main__":
    main()
