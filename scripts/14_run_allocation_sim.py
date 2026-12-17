"""CLI script 14: Run equitable allocation simulator & concurrency stress tests (EXP-010, EXP-011)."""

from __future__ import annotations

import time

from aifurgood.allocation_sim import run_allocation_experiments


def main() -> None:
    t0 = time.perf_counter()
    res = run_allocation_experiments()
    elapsed = time.perf_counter() - t0
    print(f"Allocation experiments completed in {elapsed:.2f}s")
    for r in res["budget_scenarios"]["budget_40pct"]:
        print(
            f"  40% budget | {r['policy']:24s} | covered={r['pct_eligible_needs_covered']:5.2f}% | "
            f"high_welfare={r['high_welfare_need_coverage_pct']:5.2f}% | "
            f"high_risk={r['high_adoption_risk_coverage_pct']:5.2f}% | gini={r['rescuer_funding_gini']:.4f} | "
            f"overspend={r['overspend_cents']}"
        )
    st = res["exp011_concurrency_stress"]
    print(
        f"EXP-011 concurrency: requests={st['total_concurrent_requests']}, committed={st['unique_tx_committed']}, "
        f"dup_credits={st['duplicate_credits']}, overspend={st['overspend_cents']}, conserved={st['invariant_conserved']}"
    )


if __name__ == "__main__":
    main()
