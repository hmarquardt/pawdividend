"""Phase 2E: export a synthetic workspace from the Durable Object storage adapter and
restore it into the standalone SQLite implementation, verifying record counts,
per-currency ledger balances and ledger reconciliation.

No Cloudflare resource is created. The workspace runs through
DurableObjectSqlAdapter over DurableObjectSqlEmulator (the DO SQL surface), seeded
from the same synthetic demo data as the application. Results are written to
artifacts/public/phase2e_portability_roundtrip.json.
"""

from __future__ import annotations

import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from pawdividend.app import _workspace_app
from pawdividend.demo_data import reset_demo_database
from pawdividend.intelligence import IntelligenceService
from pawdividend.portability import export_workspace, restore_workspace, workspace_fingerprint
from pawdividend.privacy import PrivacyService
from pawdividend.storage import (
    DurableObjectSqlAdapter,
    DurableObjectSqlEmulator,
    SqliteTransactionAdapter,
)

OUT = Path("artifacts/public/phase2e_portability_roundtrip.json")
ACTOR = {"X-Demo-User-Id": "usr_donor_2"}
OPERATOR = {"X-Demo-User-Id": "usr_operator_1"}


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        seed = tmp_path / "seed.db"
        reset_demo_database(seed, intelligence=IntelligenceService(), privacy=PrivacyService())
        reader = SqliteTransactionAdapter.open(seed)
        try:
            seed_statements = reader.dump_statements()
        finally:
            reader.close()

        # 1. Workspace on the Durable Object SQL adapter (emulated surface).
        emulator = DurableObjectSqlEmulator()
        do_adapter = DurableObjectSqlAdapter(emulator)
        workspace = _workspace_app(
            seed, IntelligenceService(), PrivacyService(),
            storage=do_adapter, seed_statements=seed_statements,
        )
        activity: list[dict] = []
        with TestClient(workspace) as client:
            boot = client.get("/api/bootstrap").json()
            campaign = next(
                c for c in boot["campaigns"]
                if c["status"] == "active" and c["auto_reversion_consent"]
            )
            need = next(
                n for n in boot["needs"]
                if n["eligibility_status"] == "approved" and n["currency"] == campaign["currency"]
                and n["remaining_cents"] >= 5000
            )
            gift = client.post("/api/donor/contribute", headers=ACTOR, json={
                "campaign_id": campaign["id"], "need_id": need["id"],
                "currency": campaign["currency"], "donor_amount_cents": 5000,
                "idempotency_key": "phase2e-roundtrip-gift-1", "payment_outcome": "settled",
            })
            gift_body = gift.json()
            activity.append({
                "step": "contribution", "status": gift.status_code,
                "contribution_id": gift_body.get("contribution", {}).get("id"),
                "matched_cents": gift_body.get("contribution", {}).get("matched_cents"),
            })

            animal = client.post("/api/rescuer/animals", headers={"X-Demo-User-Id": "usr_rescuer_1"}, json={
                "organization_id": "org_penang_ind", "fictional_name": "Harimau (Roundtrip Fictional)",
                "species": "Dog", "age_months": 30, "sterilized_or_vaccinated": True,
                "state_region": "Penang", "bio_summary": "Fictional roundtrip profile.",
            })
            activity.append({
                "step": "animal_create", "status": animal.status_code,
                "advisory_available": animal.json().get("advisory_comparator", {}).get("advisory_available"),
            })

            settle = client.post(
                f"/api/operator/campaigns/{campaign['id']}/expire-settle", headers=OPERATOR,
                json={"grant_authorized": True, "early_close_reason": "Phase 2E portability roundtrip close"},
            )
            settle_body = settle.json()
            activity.append({
                "step": "early_close_settle", "status": settle.status_code,
                "campaign_status": settle_body.get("campaign", {}).get("status"),
                "reversion_grants": len(settle_body.get("reversion_allocations", [])),
            })

            rec = client.get("/api/operator/reconcile", headers=OPERATOR).json()
            activity.append({"step": "reconcile_before_export", "reconciled_exact": bool(rec.get("reconciled_exact"))})

            # 2. Export through the storage port while the workspace is on DO SQL.
            bundle = export_workspace(do_adapter)

        # 3. Restore into a fresh standalone SQLite database and verify.
        restored_path = tmp_path / "restored_standalone.db"
        result = restore_workspace(bundle, restored_path)

        standalone = _workspace_app(restored_path, IntelligenceService(), PrivacyService())
        with TestClient(standalone) as client:
            restored_rec = client.get("/api/operator/reconcile", headers=OPERATOR).json()
            resource = client.get("/api/rescuer/animals", headers={"X-Demo-User-Id": "usr_rescuer_1"})
            activity.append({
                "step": "reconcile_after_restore",
                "reconciled_exact": bool(restored_rec.get("reconciled_exact")),
                "invariant_zero_overspend": bool(restored_rec.get("invariant_zero_overspend")),
                "invariant_charitable_net_matches_needs": bool(restored_rec.get("invariant_charitable_net_matches_needs")),
            })
            restored_fp = workspace_fingerprint(standalone.state.conn)

        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "schema": bundle["schema"],
            "source_backend": bundle["backend"],
            "emulator_statements_executed": emulator.statements_executed,
            "statement_count": bundle["statement_count"],
            "export_fingerprint": bundle["fingerprint"],
            "restored_fingerprint": result["fingerprint"],
            "verification": result["verification"],
            "fingerprint_matches_http_restore": restored_fp == result["fingerprint"],
            "activity": activity,
            "simulated_only": True,
        }
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(payload, indent=1))
        print(json.dumps({
            "verification": result["verification"],
            "record_counts": result["fingerprint"]["record_counts"],
            "ledger_bucket_net_cents": result["fingerprint"]["ledger_bucket_net_cents"],
            "reconciliation": result["fingerprint"]["reconciliation"],
            "activity": activity,
        }, indent=1))


if __name__ == "__main__":
    main()
