"""CLI script 15: Run computational efficiency & ONNX benchmarks (EXP-012)."""

from __future__ import annotations

import time

from aifurgood.benchmarks import run_efficiency_benchmarks


def main() -> None:
    t0 = time.perf_counter()
    res = run_efficiency_benchmarks()
    elapsed = time.perf_counter() - t0
    vb = res["vision_onnx_benchmark"]
    tb = res["tabular_and_ledger_benchmark"]
    ct = res["projected_hosting_costs"]["tiers"]
    print(
        f"Efficiency benchmarks completed in {elapsed:.2f}s "
        f"(peak RSS {res['measured_hardware_process']['peak_process_rss_mb']} MB)"
    )
    print(
        f"ONNX MobileNetV3: {vb['onnx_artifact_mb']} MB, cold={vb['ort_cpu_cold_start_ms']} ms, "
        f"warm p50={vb['ort_cpu_warm_batch1']['p50_ms']} ms (vs torch CPU {vb['pytorch_cpu_warm_batch1']['p50_ms']} ms), "
        f"batch32={vb['ort_cpu_batch32_img_per_sec']} img/s"
    )
    print(
        f"LightGBM: {tb['lgbm_artifact_mb']} MB, warm p50={tb['lgbm_warm_batch1']['p50_ms']} ms | "
        f"Karlan policy p50={tb['karlan_linear_policy_warm_batch1']['p50_ms']} ms | "
        f"8-thread RPS={tb['concurrent_8thread_lgbm_plus_ledger_800reqs']['throughput_rps']}"
    )
    print(
        f"Estimated monthly cost: 1k=${ct['mau_1000']['lightweight_cached_estimated_usd_per_month']}, "
        f"10k=${ct['mau_10000']['lightweight_cached_estimated_usd_per_month']}, "
        f"100k=${ct['mau_100000']['lightweight_cached_estimated_usd_per_month']}"
    )


if __name__ == "__main__":
    main()
