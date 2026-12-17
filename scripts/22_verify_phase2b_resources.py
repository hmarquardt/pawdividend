"""Measure local workspace overhead and report explicitly hypothetical USD scenarios."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from aifurgood.config import ARTIFACTS_PUBLIC_DIR, GLOBAL_SEED
from aifurgood.governance import get_process_peak_rss_mb, save_json
from pawdividend.allocation_research import compare_all_policies, generate_independent_synthetic_cohort
from pawdividend.app import create_app
from pawdividend.economics import benchmark_phase1_workload, compute_economics_matrix


def economics():
    output = []
    for scenario, tiers in compute_economics_matrix()["scenarios"].items():
        tier = tiers[0]
        costs = tier["organizational_costs_usd"]
        gift = tier["workload"]["hypothetical_gross_donor_usd"]
        sponsor = tier["workload"]["hypothetical_sponsor_match_usd"]
        fees = tier["payment_processing_usd"]
        allowance = 0.05 * sponsor
        # Sensitivity inputs, with no vendor quote, payer promise, or humanitarian revenue.
        standalone = 5 + 3 + fees + costs["subtotal_non_technical"]
        integrated = (
            2 + 1 + fees + 0.5 * costs["rescuer_verification"] + costs["sponsor_acquisition"]
            + 0.5 * costs["support_and_moderation"] + 0.5 * costs["maintenance_engineering"]
        )
        output.append({
            "scenario": scenario, "mau": 1000, "gross_gifts_hypothetical_usd": gift,
            "sponsor_match_hypothetical_usd": sponsor, "payment_processing_estimated_usd": fees,
            "separate_sponsor_allowance_hypothetical_usd": round(allowance, 2),
            "standalone_total_estimated_usd": round(standalone, 2),
            "integrated_total_estimated_usd": round(integrated, 2),
            "standalone_subsidy_gap_estimated_usd": round(standalone - allowance, 2),
            "integrated_subsidy_gap_estimated_usd": round(integrated - allowance, 2),
            "actual_incremental_fundraising_observed": None,
        })
    return output


def workspaces():
    with TemporaryDirectory() as path:
        started = perf_counter()
        app = create_app(Path(path) / "new.db")
        startup_ms = (perf_counter() - started) * 1000
        with TestClient(app) as control:
            assert control.get("/api/health").status_code == 200
            def run_session(number):
                client = TestClient(app, headers={"X-Sandbox-Intent": "demo"})
                start = perf_counter()
                assert client.post("/api/session").status_code == 200
                session_ms = (perf_counter() - start) * 1000
                start = perf_counter()
                result = client.get("/api/bootstrap")
                assert result.status_code == 200
                boot_ms = (perf_counter() - start) * 1000
                start = perf_counter()
                gift = client.post("/api/donor/contribute", headers={"X-Demo-User-Id": "usr_donor_1"}, json={
                    "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
                    "donor_amount_cents": 143 + number, "idempotency_key": "benchmark-checkout",
                    "require_match": True,
                })
                tx_ms = (perf_counter() - start) * 1000
                assert gift.status_code == 200
                assert gift.json()["receipt"]["donor_gift_cents"] == 143 + number
                assert client.get("/api/operator/reconcile", headers={"X-Demo-User-Id": "usr_operator_1"}).json()["reconciled_exact"]
                return session_ms, boot_ms, tx_ms, len(result.content)
            with ThreadPoolExecutor(max_workers=8) as executor:
                runs = list(executor.map(run_session, range(16)))
            files = list(app.state.workspaces.seed_path.parent.glob("*.db*"))
            return {
                "scenario": "Local in-process ASGI with real isolated SQLite files and synthetic writes",
                "sessions": len(runs), "workers": 8, "cold_fixture_start_ms": round(startup_ms, 2),
                "median_session_open_ms": round(sorted(row[0] for row in runs)[len(runs) // 2], 2),
                "median_bootstrap_ms": round(sorted(row[1] for row in runs)[len(runs) // 2], 2),
                "median_gift_ms": round(sorted(row[2] for row in runs)[len(runs) // 2], 2),
                "max_bootstrap_bytes": max(row[3] for row in runs),
                "database_and_sidecar_total_bytes_including_seed": sum(f.stat().st_size for f in files),
                "peak_rss_mb": get_process_peak_rss_mb(),
            }


def main():
    policy = []
    for seed in (GLOBAL_SEED, 43, 44):
        for regime in ("baseline_correlated", "independent_visual_shuffled", "uncorrelated_need_vs_risk"):
            cohort = generate_independent_synthetic_cohort(regime=regime, seed=seed)
            for elasticity in (1.0, 0.8, 0.6):
                policy.append({"seed": seed, "regime": regime, **compare_all_policies(
                    cohort, budget_pct=0.4, hybrid_elasticity_multiplier=elasticity,
                )})
    save_json(ARTIFACTS_PUBLIC_DIR / "phase2b_resources_and_economics.json", {
        "observed_local_workspace": workspaces(),
        "observed_direct_ledger": benchmark_phase1_workload(),
        "estimated_economics": economics(),
        "synthetic_allocation": policy,
    })


if __name__ == "__main__":
    main()
