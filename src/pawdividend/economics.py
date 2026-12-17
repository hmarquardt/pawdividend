"""Workstream 9: Transparent operating economics & local Phase 1 workload benchmarks."""

from __future__ import annotations

import math
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from aifurgood.governance import get_process_peak_rss_mb, save_json, utc_now_iso
from aifurgood.config import ARTIFACTS_PUBLIC_DIR
from pawdividend.charity_admin import CharityAdminService
from pawdividend.config import DEMO_IMAGES_DIR
from pawdividend.demo_data import reset_demo_database
from pawdividend.intelligence import IntelligenceService
from pawdividend.ledger import AccountingLedger
from pawdividend.payment_adapter import SimulatedPaymentAdapter
from pawdividend.receipts import ReceiptService
from pawdividend.db import connect_db


SCENARIO_PARAMS: dict[str, dict[str, float]] = {
    "conservative": {
        "sessions_per_mau_month": 1.8,
        "donor_conversion_rate": 0.015,
        "avg_gift_usd": 18.0,
        "new_profiles_ratio_mau": 0.03,
        "payment_fee_pct": 0.032,
        "payment_fixed_usd": 0.35,
        "rescuer_verify_hours_per_1k": 6.0,
        "sponsor_acq_cost_usd_per_1k": 18.0,
        "support_mod_hours_per_1k": 5.0,
        "hourly_ops_usd": 18.0,
        "infra_maint_base_usd": 15.0,
    },
    "expected": {
        "sessions_per_mau_month": 2.4,
        "donor_conversion_rate": 0.025,
        "avg_gift_usd": 24.0,
        "new_profiles_ratio_mau": 0.025,
        "payment_fee_pct": 0.029,
        "payment_fixed_usd": 0.30,
        "rescuer_verify_hours_per_1k": 3.0,
        "sponsor_acq_cost_usd_per_1k": 10.0,
        "support_mod_hours_per_1k": 2.5,
        "hourly_ops_usd": 15.0,
        "infra_maint_base_usd": 10.0,
    },
    "favorable": {
        "sessions_per_mau_month": 3.2,
        "donor_conversion_rate": 0.045,
        "avg_gift_usd": 28.0,
        "new_profiles_ratio_mau": 0.02,
        "payment_fee_pct": 0.022,
        "payment_fixed_usd": 0.25,
        "rescuer_verify_hours_per_1k": 1.5,
        "sponsor_acq_cost_usd_per_1k": 5.0,
        "support_mod_hours_per_1k": 1.5,
        "hourly_ops_usd": 12.0,
        "infra_maint_base_usd": 6.0,
    },
}


def compute_economics_matrix() -> dict[str, Any]:
    """Compute Conservative / Expected / Favorable operating economics across 1k, 10k, 100k MAU."""
    matrix: dict[str, Any] = {}
    for scenario_name, p in SCENARIO_PARAMS.items():
        tiers: list[dict[str, Any]] = []
        for mau in (1_000, 10_000, 100_000):
            k_scale = mau / 1_000.0
            inferences = int(mau * p["sessions_per_mau_month"] * 3.0)  # cached list scoring
            images_processed = int(mau * p["new_profiles_ratio_mau"] * 2.0)
            tx_count = int(round(mau * p["donor_conversion_rate"]))
            gross_donor_usd = round(tx_count * p["avg_gift_usd"], 2)
            # Capped 1:1 sponsor pool assumed to cover ~60% of gifts in sandbox model (explicit hypothesis!)
            sponsor_match_usd = round(gross_donor_usd * 0.60, 2)

            # 1. Technical infrastructure costs (based on Phase 0B/Phase 1 measured ONNX + SQLite/VPS footprints)
            compute_usd = round(0.85 * (k_scale ** 0.58), 2)
            storage_backup_usd = round(0.25 + 0.15 * k_scale, 2)
            image_proc_usd = round(0.01 * (images_processed / 100.0), 2)
            technical_infra_usd = round(compute_usd + storage_backup_usd + image_proc_usd, 2)

            # 2. Payment gateway transaction fees (borne at checkout or by partner charity)
            payment_processing_usd = round(
                gross_donor_usd * p["payment_fee_pct"] + tx_count * p["payment_fixed_usd"],
                2,
            )

            # 3. Non-technical human/organizational operating costs
            rescuer_verification_usd = round(p["rescuer_verify_hours_per_1k"] * p["hourly_ops_usd"] * (k_scale ** 0.72), 2)
            sponsor_acquisition_usd = round(p["sponsor_acq_cost_usd_per_1k"] * (k_scale ** 0.78), 2)
            support_moderation_usd = round(p["support_mod_hours_per_1k"] * p["hourly_ops_usd"] * (k_scale ** 0.75), 2)
            maintenance_usd = round(float(p["infra_maint_base_usd"] * (1.0 + 0.18 * math.log10(k_scale + 1.0) * 3.0)), 2)
            org_non_tech_usd = round(
                rescuer_verification_usd + sponsor_acquisition_usd + support_moderation_usd + maintenance_usd,
                2,
            )

            total_org_cost_usd = round(technical_infra_usd + payment_processing_usd + org_non_tech_usd, 2)
            # Recovery model comparisons (NEVER skimming charitable gifts)
            sponsor_admin_5pct_usd = round(sponsor_match_usd * 0.05, 2)
            sponsor_admin_8pct_usd = round(sponsor_match_usd * 0.08, 2)

            tiers.append(
                {
                    "mau": mau,
                    "workload": {
                        "interaction_sessions": int(mau * p["sessions_per_mau_month"]),
                        "inference_calls_scored": inferences,
                        "new_images_processed": images_processed,
                        "simulated_transactions": tx_count,
                        "hypothetical_gross_donor_usd": gross_donor_usd,
                        "hypothetical_sponsor_match_usd": sponsor_match_usd,
                    },
                    "technical_costs_usd": {
                        "compute_hosting": compute_usd,
                        "storage_and_backups": storage_backup_usd,
                        "image_processing": image_proc_usd,
                        "subtotal_technical": technical_infra_usd,
                    },
                    "payment_processing_usd": payment_processing_usd,
                    "organizational_costs_usd": {
                        "rescuer_verification": rescuer_verification_usd,
                        "sponsor_acquisition": sponsor_acquisition_usd,
                        "support_and_moderation": support_moderation_usd,
                        "maintenance_engineering": maintenance_usd,
                        "subtotal_non_technical": org_non_tech_usd,
                    },
                    "total_organizational_cost_usd": total_org_cost_usd,
                    "cost_recovery_options": {
                        "sponsor_5pct_separate_allowance_usd": sponsor_admin_5pct_usd,
                        "sponsor_8pct_separate_allowance_usd": sponsor_admin_8pct_usd,
                        "net_operating_subsidy_needed_at_5pct_usd": round(
                            total_org_cost_usd - sponsor_admin_5pct_usd, 2
                        ),
                        "donor_gifts_skimmed_usd": 0.0,
                    },
                }
            )
        matrix[scenario_name] = tiers

    return {
        "evidence_type": "estimated",
        "unvalidated_assumptions_notice": (
            "Sponsor acquisition rate, donor conversion (1.5%-4.5%), average gift size, "
            "and repeat engagement are NOT empirically validated in PetFinder Malaysia."
        ),
        "scenarios": matrix,
    }


def benchmark_phase1_workload() -> dict[str, Any]:
    """Measure local Phase 1 scoring latency, concurrent WAL ledger throughput, and peak RSS."""
    intel = IntelligenceService()
    sample_img = DEMO_IMAGES_DIR / "pet_01_bintang.png"
    # Cold and warm runtime rule assessment
    t0 = time.perf_counter()
    _ = intel.score_profile_and_need(
        species="Dog",
        age_months=36.0,
        is_mixed_breed=True,
        image_path=sample_img,
        expense_category="medical_treatment",
        target_cents=30_000,
    )
    intel_cold_ms = (time.perf_counter() - t0) * 1000.0

    warm_ms = []
    for _ in range(30):
        t_w = time.perf_counter()
        _ = intel.score_profile_and_need(
            species="Dog",
            age_months=36.0,
            is_mixed_breed=True,
            image_path=sample_img,
            expense_category="medical_treatment",
            target_cents=30_000,
        )
        warm_ms.append((time.perf_counter() - t_w) * 1000.0)

    # Concurrent contribution + WAL reconciliation throughput inside temporary DB
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "bench.db"
        reset_demo_database(db_path, intelligence=intel)
        conn = connect_db(db_path)
        lock = threading.Lock()
        admin = CharityAdminService(conn, lock)
        receipts = ReceiptService(conn, lock)
        ledger = AccountingLedger(conn, lock, SimulatedPaymentAdapter("sandbox"), receipts)
        sp = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_sponsor_1'").fetchone())
        dn = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_donor_1'").fetchone())
        op = dict(conn.execute("SELECT * FROM users WHERE id = 'usr_operator_1'").fetchone())

        # Create high-target need & active campaign for pure write-throughput timing
        conn.execute(
            """
            INSERT INTO funding_needs (
                id, animal_id, organization_id, need_scope, category, title, currency,
                target_cents, funded_cents, urgency_tier, has_supporting_doc,
                supporting_doc_ref, welfare_need_score, eligibility_status,
                reviewed_by, reviewed_at, completion_status, completion_note, completed_at, created_at
            )
            VALUES ('need_bench', 'anm_01', 'org_kl_paws', 'animal_specific', 'medical_treatment',
                    'Benchmark Need', 'MYR', 50000000, 0, 'medium', 1, 'SIM-BENCH.pdf', 0.80, 'approved',
                    'usr_operator_1', ?, 'open', '', NULL, ?)
            """,
            (utc_now_iso(), utc_now_iso()),
        )
        conn.commit()
        cmp_b = ledger.create_campaign(
            campaign_id="cmp_bench",
            sponsor_user=sp,
            sponsor_org_name="Bench Sponsor",
            title="Bench Campaign",
            currency="MYR",
            jurisdiction_scope="MY",
            eligible_states=["ALL"],
            eligible_categories=["ALL"],
            max_match_per_contrib_cents=1_000,
            committed_budget_cents=5_000_000,
            auto_reversion_consent=True,
        )

        def _worker(idx: int) -> float:
            tw0 = time.perf_counter()
            ledger.process_contribution(
                donor_user=dn,
                campaign_id=cmp_b["id"],
                need_id="need_bench",
                currency="MYR",
                donor_amount_cents=1_000,
                idempotency_key=f"bench-tx-{idx}",
            )
            return (time.perf_counter() - tw0) * 1000.0

        t_conc0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=8) as ex:
            tx_latencies = list(ex.map(_worker, range(200)))
        conc_sec = time.perf_counter() - t_conc0
        rec = ledger.reconcile()
        _ = admin
        _ = op
        conn.close()

    return {
        "evidence_type": "observed",
        "intelligence_cold_ms": round(intel_cold_ms, 2),
        "intelligence_warm_p50_ms": round(float(np.percentile(warm_ms, 50)), 2),
        "intelligence_warm_p95_ms": round(float(np.percentile(warm_ms, 95)), 2),
        "concurrent_8thread_200_tx_seconds": round(conc_sec, 3),
        "concurrent_tx_per_second": round(200.0 / max(1e-6, conc_sec), 1),
        "tx_warm_p50_ms": round(float(np.percentile(tx_latencies, 50)), 2),
        "tx_warm_p95_ms": round(float(np.percentile(tx_latencies, 95)), 2),
        "reconcile_zero_overspend": rec["invariant_zero_overspend"],
        "peak_process_rss_mb": get_process_peak_rss_mb(),
    }


def run_economics_and_benchmarks() -> dict[str, Any]:
    out = {
        "generated_utc": utc_now_iso(),
        "local_runtime_benchmarks": benchmark_phase1_workload(),
        "operating_economics": compute_economics_matrix(),
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "phase1_benchmarks_and_economics.json", out)
    return out
