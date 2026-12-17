"""Run Phase 1 operating economics model & local workload benchmarks."""

from __future__ import annotations

import json

from pawdividend.economics import run_economics_and_benchmarks

if __name__ == "__main__":
    out = run_economics_and_benchmarks()
    print(json.dumps(out["local_runtime_benchmarks"], indent=2))
    print("Expected 1k / 10k / 100k technical:", [t["technical_costs_usd"]["subtotal_technical"] for t in out["operating_economics"]["scenarios"]["expected"]])
    print("Expected 1k / 10k / 100k total_org:", [t["total_organizational_cost_usd"] for t in out["operating_economics"]["scenarios"]["expected"]])
