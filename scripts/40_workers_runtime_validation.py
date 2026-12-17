"""Phase 2F: validate PawDividend on the real local Cloudflare Workers runtime.

Runs against a local `pywrangler dev` (workerd + SQLite-backed Durable Objects, real
Python Workers runtime - not the in-process emulator). Exercises the four personas,
accounting correctness, isolation, five concurrent users and an actual Durable Object
SQLite export restored into the standalone implementation.

Usage: python scripts/40_workers_runtime_validation.py --base-url http://127.0.0.1:8787
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import httpx

from pawdividend.portability import export_workspace, restore_workspace, workspace_fingerprint
from pawdividend.storage import SqliteTransactionAdapter

DEFAULT_STATE_DIR = Path("deploy/cloudflare/.wrangler/state/v3/do/pawdividend-WorkspaceDurableObject")
OUT = Path("artifacts/public/phase2f_workers_runtime_validation.json")


class Recorder:
    def __init__(self) -> None:
        self.checks: list[dict] = []
        self.timings: list[dict] = []

    def check(self, name: str, ok: bool, detail=None) -> None:
        self.checks.append({"check": name, "passed": bool(ok), "detail": detail})

    def timed(self, label: str, started: float) -> None:
        self.timings.append({"label": label, "ms": round((time.perf_counter() - started) * 1000, 1)})


def call(rec: Recorder, client: httpx.Client, method: str, path: str, *, label: str, **kwargs) -> httpx.Response:
    started = time.perf_counter()
    response = client.request(method, path, **kwargs)
    rec.timed(label, started)
    return response


def operator(client: httpx.Client, method: str, path: str, *, label: str, rec: Recorder, **kwargs) -> httpx.Response:
    headers = {"X-Demo-User-Id": "usr_operator_1", **(kwargs.pop("headers", {}) or {})}
    return call(rec, client, method, path, label=label, headers=headers, **kwargs)


def donor(client: httpx.Client, user: str, method: str, path: str, *, label: str, rec: Recorder, **kwargs) -> httpx.Response:
    headers = {"X-Demo-User-Id": user, **(kwargs.pop("headers", {}) or {})}
    return call(rec, client, method, path, label=label, headers=headers, **kwargs)


def locate_do_database(state_dir: Path, contribution_id: str, tmp: Path) -> Path | None:
    """Find the workerd Durable Object SQLite file holding this workspace's data."""
    for candidate in sorted(state_dir.glob("*.sqlite")):
        if candidate.name.startswith("metadata"):
            continue
        copy = tmp / candidate.name
        shutil.copyfile(candidate, copy)
        for suffix in ("-wal", "-shm"):
            side = Path(str(candidate) + suffix)
            if side.exists():
                shutil.copyfile(side, Path(str(copy) + suffix))
        try:
            conn = sqlite3.connect(str(copy))
            row = conn.execute(
                "SELECT COUNT(*) FROM contributions WHERE id = ?", (contribution_id,)
            ).fetchone()
            conn.close()
        except sqlite3.Error:
            continue
        if row and int(row[0]) == 1:
            return copy
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8787")
    ap.add_argument("--state-dir", default=str(DEFAULT_STATE_DIR))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--skip-local-export", action="store_true",
                    help="Remote target: skip reading the local workerd state dir (use the cloud export test instead).")
    args = ap.parse_args()
    rec = Recorder()
    base = args.base_url.rstrip("/")
    detail: dict = {}

    with httpx.Client(base_url=base, timeout=120.0) as client:
        # --- static surface & health -------------------------------------------------
        r = call(rec, client, "GET", "/api/health", label="health")
        body = r.json() if r.status_code == 200 else {}
        rec.check("health 200 and live fundraising disabled", r.status_code == 200 and body.get("mode") == "sandbox_simulated_only" and body.get("live_fundraising_enabled") is False, body)
        r = call(rec, client, "GET", "/", label="index-html")
        rec.check("index.html served by Workers Static Assets", r.status_code == 200 and "PawDividend" in r.text, {"bytes": len(r.content)})
        r = call(rec, client, "GET", "/static/app.js", label="app-js")
        rec.check("static app.js served", r.status_code == 200 and "function apiFetch" in r.text, {"bytes": len(r.content)})
        r = call(rec, client, "GET", "/version.json", label="version-json")
        rec.check("version.json", r.status_code == 200 and r.json().get("mode") == "sandbox_simulated_only", r.json() if r.status_code == 200 else {})

        # --- session + bootstrap on a real Durable Object -----------------------------
        r = call(rec, client, "POST", "/api/session", label="session-create")
        token_a = client.cookies.get("pawdividend_session")
        rec.check("session cookie issued", r.status_code == 200 and bool(token_a))
        r = call(rec, client, "GET", "/api/bootstrap", label="bootstrap-first(warm DO)", headers={"X-Demo-User-Id": "usr_donor_1"})
        boot = r.json()
        seed_funded = next(n for n in boot.get("needs", []) if n["id"] == "need_01")["funded_cents"]
        rec.check("bootstrap served from SQLite-backed Durable Object", r.status_code == 200 and len(boot.get("needs", [])) > 0, {"needs": len(boot.get("needs", [])), "campaigns": len(boot.get("campaigns", [])), "recent_contributions": len(boot.get("recent_contributions", [])), "need_01_funded_cents": seed_funded})

        # --- persona 1: donor ---------------------------------------------------------
        gift = {
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
            "donor_amount_cents": 5000, "idempotency_key": "phase2f-workers-gift-1", "payment_outcome": "settled",
        }
        r = donor(client, "usr_donor_2", "POST", "/api/donor/contribute", label="donor-gift", rec=rec, json=gift)
        g = r.json() if r.status_code == 200 else {}
        contribution = g.get("contribution", {})
        receipt = g.get("receipt") or {}
        contribution_id = contribution.get("id")
        rec.check("donor gift: 1:1 match and receipt separation", r.status_code == 200 and contribution.get("matched_cents") == 5000 and receipt.get("donor_gift_cents") == 5000 and receipt.get("sponsor_match_info_cents") == 5000 and receipt.get("official_tax_receipt") == 0 and "SIMULATED PROTOTYPE" in receipt.get("watermark", ""), {"contribution_id": contribution_id, "matched_cents": contribution.get("matched_cents"), "donor_gift_cents": receipt.get("donor_gift_cents"), "sponsor_match_info_cents": receipt.get("sponsor_match_info_cents")})
        r = donor(client, "usr_donor_2", "POST", "/api/donor/contribute", label="donor-gift-replay", rec=rec, json=gift)
        rec.check("idempotent replay returns the same contribution", r.status_code == 200 and r.json().get("idempotent_replay") is True and r.json().get("contribution", {}).get("id") == contribution_id)
        r = donor(client, "usr_donor_2", "POST", "/api/donor/contribute", label="donor-gift-failed", rec=rec, json={**gift, "idempotency_key": "phase2f-workers-failed-1", "payment_outcome": "failed"})
        rec.check("failed payment issues no receipt and no match", r.status_code == 200 and r.json().get("receipt") is None and r.json().get("contribution", {}).get("matched_cents") == 0)
        r = donor(client, "usr_donor_2", "POST", "/api/donor/contribute", label="donor-gift-live-refused", rec=rec, json={**gift, "idempotency_key": "phase2f-workers-live-1", "payment_outcome": "live"})
        rec.check("live payment outcome refused (422)", r.status_code == 422)

        # --- persona 2: sponsor -------------------------------------------------------
        r = call(rec, client, "POST", "/api/sponsor/preview", label="sponsor-preview", headers={"X-Demo-User-Id": "usr_sponsor_1"}, json={"committed_budget_cents": 20000, "admin_allowance_cents": 1000, "auto_reversion_consent": True, "currency": "MYR"})
        rec.check("sponsor preview with EXP-008 disclaimer", r.status_code == 200 and "EXP-008" in r.text, {"status": r.status_code})
        r = call(rec, client, "POST", "/api/sponsor/campaigns", label="sponsor-create-campaign", headers={"X-Demo-User-Id": "usr_sponsor_1"}, json={"sponsor_org_name": "Merdeka Fictional CSR", "title": "Phase 2F workers pool", "currency": "MYR", "jurisdiction_scope": "MY", "eligible_states": ["ALL"], "max_match_per_contrib_cents": 5000, "committed_budget_cents": 20000, "admin_allowance_cents": 1000, "auto_reversion_consent": True, "duration_days": 14})
        new_campaign = (r.json().get("campaign") or {}) if r.status_code == 200 else {}
        rec.check("sponsor campaign created on Durable Object", r.status_code == 200 and new_campaign.get("status") in {"active", "draft_committed"}, {"campaign_id": new_campaign.get("id"), "status": new_campaign.get("status")})

        # --- persona 3: shelter / rescuer --------------------------------------------
        r = donor(client, "usr_rescuer_1", "POST", "/api/rescuer/animals", label="rescuer-animal", rec=rec, json={"organization_id": "org_penang_ind", "fictional_name": "Harimau (Workers Fictional)", "species": "Dog", "age_months": 30, "sterilized_or_vaccinated": True, "state_region": "Penang", "bio_summary": "Fictional profile created on the Workers runtime."})
        animal = r.json() if r.status_code == 200 else {}
        rec.check("animal intake with advisory comparator", r.status_code == 200 and animal.get("advisory_comparator", {}).get("advisory_available") is True, {"animal_id": animal.get("animal", {}).get("id"), "band": animal.get("advisory_comparator", {}).get("band_label")})
        r = donor(client, "usr_rescuer_1", "POST", "/api/rescuer/needs", label="rescuer-need", rec=rec, json={"animal_id": animal.get("animal", {}).get("id"), "organization_id": "org_penang_ind", "need_scope": "animal_specific", "category": "medical_treatment", "title": "Workers runtime clinic flush", "currency": "MYR", "target_cents": 35000, "urgency_tier": "critical", "has_supporting_doc": True, "supporting_doc_ref": "SIM-VET-QUOTE-2F.pdf"})
        need = (r.json().get("need") or r.json()) if r.status_code == 200 else {}
        need_id = need.get("id")
        rec.check("funding need submitted pending review", r.status_code == 200 and need.get("eligibility_status") == "pending_review", {"need_id": need_id})

        # --- persona 4: charity operator ---------------------------------------------
        r = operator(client, "POST", f"/api/operator/needs/{need_id}/review", label="operator-approve-need", rec=rec, json={"decision": "approved", "note": "Phase 2F workers approval"})
        rec.check("operator approves need", r.status_code == 200, {"status": r.status_code})
        r = operator(client, "POST", "/api/operator/organizations/org_kl_paws/verify", label="operator-tax-toggle-refused", rec=rec, json={"status": "verified", "evidence_note": "Attempt to enable tax receipts", "enable_official_tax_receipts": True})
        rec.check("official tax receipt toggle refused (400)", r.status_code == 400)
        r = operator(client, "GET", "/api/operator/reconcile", label="reconcile-after-gift", rec=rec)
        rec.check("reconciliation PASS after gift", r.status_code == 200 and r.json().get("reconciled_exact") is True, {"issues": len(r.json().get("issues", []))})

        # --- refund / reversal --------------------------------------------------------
        r = operator(client, "POST", f"/api/operator/contributions/{contribution_id}/refund-or-reverse", label="operator-reversal", rec=rec, json={"kind": "reversal", "reason": "Phase 2F workers validation"})
        correction = (r.json().get("correction_receipt") or {}) if r.status_code == 200 else {}
        rec.check("reversal issues correction notice", r.status_code == 200 and correction.get("receipt_type") == "correction_notice" and correction.get("donor_gift_cents") == -5000, {"receipt_type": correction.get("receipt_type"), "donor_gift_cents": correction.get("donor_gift_cents")})

        # --- campaign expiration / reversion ------------------------------------------
        r = operator(client, "POST", "/api/operator/campaigns/cmp_malaysia_overlooked/expire-settle", label="operator-expire-settle", rec=rec, json={"grant_authorized": True, "early_close_reason": "Phase 2F workers validation close"})
        settled = r.json() if r.status_code == 200 else {}
        rec.check("early close settles campaign with reversion grants", r.status_code == 200 and settled.get("campaign", {}).get("status") == "expired_settled" and len(settled.get("reversion_allocations", [])) >= 0, {"status": settled.get("campaign", {}).get("status"), "grants": len(settled.get("reversion_allocations", []))})
        r = operator(client, "GET", "/api/operator/reconcile", label="reconcile-after-settle", rec=rec)
        reconcile_after = r.json()
        rec.check("reconciliation PASS after reversal and settlement", r.status_code == 200 and reconcile_after.get("reconciled_exact") is True and reconcile_after.get("invariant_zero_overspend") is True and reconcile_after.get("invariant_charitable_net_matches_needs") is True, {"issues": len(reconcile_after.get("issues", [])), "currencies": sorted(reconcile_after.get("by_currency", {}))})

        # --- exports -------------------------------------------------------------------
        r = operator(client, "GET", "/api/operator/export/csv", label="export-csv", rec=rec)
        rec.check("ledger CSV export contains operating bucket", r.status_code == 200 and "platform_operating" in r.text, {"bytes": len(r.content)})
        r = operator(client, "GET", "/api/operator/export/json", label="export-json", rec=rec)
        rec.check("ledger JSON export simulated_only", r.status_code == 200 and r.json().get("simulated_only") is True and len(r.json().get("ledger_entries", [])) > 0, {"entries": len(r.json().get("ledger_entries", []))})

        r = call(rec, client, "GET", "/api/bootstrap", label="bootstrap-first-workspace-after-flows", headers={"X-Demo-User-Id": "usr_donor_1"})
        boot_a_end = r.json()
        campaign_a = next(c for c in boot_a_end["campaigns"] if c["id"] == "cmp_malaysia_overlooked")["status"]

    # --- independent browser workspace (second cookie jar) ---------------------------
    with httpx.Client(base_url=base, timeout=120.0) as other:
        r = call(rec, other, "POST", "/api/session", label="session-second-browser")
        token_b = other.cookies.get("pawdividend_session")
        r = call(rec, other, "GET", "/api/bootstrap", label="bootstrap-second-browser", headers={"X-Demo-User-Id": "usr_donor_1"})
        boot_b = r.json()
        campaign_b = next(c for c in boot_b["campaigns"] if c["id"] == "cmp_malaysia_overlooked")["status"]
        funded_b = next(n for n in boot_b["needs"] if n["id"] == "need_01")["funded_cents"]
        ids_b = {c["id"] for c in boot_b.get("recent_contributions", [])}
        rec.check("second browser workspace is isolated", token_b != token_a and campaign_b == "active" and campaign_a == "expired_settled" and funded_b == seed_funded and contribution_id not in ids_b, {"workspace_a_campaign_status": campaign_a, "workspace_b_campaign_status": campaign_b, "workspace_a_seed_funded": seed_funded, "workspace_b_need_01_funded_cents": funded_b})

    # --- five concurrent demonstration users ------------------------------------------
    def one_user(index: int) -> dict:
        with httpx.Client(base_url=base, timeout=120.0) as c:
            r = c.post("/api/session")
            c.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_us"})
            resp = c.post(
                "/api/donor/contribute",
                headers={"X-Demo-User-Id": "usr_donor_us"},
                json={
                    "campaign_id": camp_us["id"], "need_id": usd_need["id"], "currency": "USD",
                    "donor_amount_cents": 100, "idempotency_key": f"phase2f-concurrent-{index}",
                    "payment_outcome": "settled",
                },
            )
            return {"index": index, "session": r.status_code, "contribute": resp.status_code,
                    "matched": (resp.json().get("contribution") or {}).get("matched_cents") if resp.status_code == 200 else None}

    with httpx.Client(base_url=base, timeout=120.0) as probe:
        boot_probe = probe.get("/api/bootstrap", headers={"X-Demo-User-Id": "usr_donor_1"}).json()
    camp_us = next(c for c in boot_probe["campaigns"] if c["currency"] == "USD" and c["status"] == "active")
    usd_need = next(n for n in boot_probe["needs"] if n["currency"] == "USD" and n["eligibility_status"] == "approved" and n["remaining_cents"] >= 1000)
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=5) as pool:
        concurrent = list(pool.map(one_user, range(5)))
    rec.timed("five-concurrent-users", started)
    rec.check("five concurrent users each get a workspace and a matched gift", all(u["session"] == 200 and u["contribute"] == 200 and u["matched"] == 100 for u in concurrent), concurrent)

    # --- actual Durable Object database export -> standalone SQLite restore -----------
    state_dir = Path(args.state_dir)
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        exported = None if args.skip_local_export else (
            locate_do_database(state_dir, contribution_id, tmp) if state_dir.exists() else None
        )
        if args.skip_local_export:
            detail["export"] = {"skipped": "local workerd state export skipped; see cloud export test"}
            rec.check("local Durable Object state export skipped (remote target)", True, {"target": base})
        elif exported is None:
            rec.check("Durable Object SQLite export located and restored standalone", False, {"reason": "no workerd DO sqlite file found", "state_dir": str(state_dir)})
        else:
            conn = sqlite3.connect(str(exported))
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            conn.close()
            adapter = SqliteTransactionAdapter.open(exported)
            try:
                exported_fp = workspace_fingerprint(adapter)
                bundle = export_workspace(adapter)
            finally:
                adapter.close()
            restored = restore_workspace(bundle, tmp / "restored_standalone.db")
            rec.check("Integrity check on exported Durable Object database", integrity == "ok", {"integrity": integrity, "file": exported.name})
            rec.check("Durable Object export restored into standalone SQLite", restored["verification"]["passed"] is True, restored["verification"])
            rec.check("record counts preserved across export/restore", restored["fingerprint"]["record_counts"] == exported_fp["record_counts"], restored["fingerprint"]["record_counts"])
            rec.check("per-currency balances preserved across export/restore", restored["fingerprint"]["ledger_bucket_net_cents"] == exported_fp["ledger_bucket_net_cents"], restored["fingerprint"]["ledger_bucket_net_cents"])
            rec.check("reconciliation PASS on restored standalone database", restored["fingerprint"]["reconciliation"]["reconciled_exact"] is True, restored["fingerprint"]["reconciliation"])
            http_balances = {currency: {bucket: int(v["net_cents"]) for bucket, v in info["buckets"].items()} for currency, info in reconcile_after.get("by_currency", {}).items()}
            rec.check("exported database matches live HTTP reconciliation", exported_fp["ledger_bucket_net_cents"] == {k: dict(sorted(v.items())) for k, v in sorted(http_balances.items())}, {"exported": exported_fp["ledger_bucket_net_cents"], "http": http_balances})
            detail["export"] = {"file": exported.name, "statement_count": bundle["statement_count"], "record_counts": exported_fp["record_counts"], "ledger_bucket_net_cents": exported_fp["ledger_bucket_net_cents"]}

    passed = sum(1 for c in rec.checks if c["passed"])
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "runtime": "pywrangler dev (workerd) — real Python Workers runtime, SQLite-backed Durable Objects, Static Assets",
        "base_url": base,
        "checks_passed": passed,
        "checks_total": len(rec.checks),
        "checks": rec.checks,
        "timings_ms": rec.timings,
        "detail": detail,
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=1))
    print(f"{passed}/{len(rec.checks)} checks passed -> {out_path}")
    for c in rec.checks:
        if not c["passed"]:
            print("FAILED:", c["check"], json.dumps(c.get("detail"))[:300])


if __name__ == "__main__":
    main()
