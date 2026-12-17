"""Phase 3: export a real Cloudflare Durable Object database and restore it into the
standalone SQLite implementation, with identifier/balance/reconciliation freshness checks.

Uses the Cloudflare API export endpoint (beta):
  GET /accounts/{account_id}/workers/durable_objects/namespaces/{namespace}/export
      ?durable_object_name=<session-token>&jurisdiction=none

The export reflects the object's durable (cold) storage and lags recent writes. This
script does NOT trust file sizes: it polls until the exported database contains the
expected transaction identifiers (contribution id, idempotency key, receipt, ledger
postings), matches live per-currency balances and reconciles exactly.

Reads the bearer token from CLOUDFLARE_API_TOKEN or the local wrangler OAuth config;
never prints or stores it. Writes artifacts/public/phase3_cloud_export_restore.json.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sqlite3
import tempfile
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import httpx

from pawdividend.portability import compare_fingerprints, export_workspace, restore_workspace, workspace_fingerprint
from pawdividend.storage import SqliteTransactionAdapter

OUT = Path("artifacts/public/phase3_cloud_export_restore.json")
WRANGLER_CFG = Path.home() / "Library/Preferences/.wrangler/config/default.toml"


def bearer_token() -> str:
    env = os.environ.get("CLOUDFLARE_API_TOKEN")
    if env:
        return env.strip()
    data = tomllib.load(open(WRANGLER_CFG, "rb"))
    token = data.get("oauth_token")
    if not token:
        raise RuntimeError("No Cloudflare credential available")
    return token


def fetch_namespace(account_id: str, token: str, service: str, cls: str) -> dict:
    req = urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}/workers/durable_objects/namespaces",
        headers={"Authorization": f"Bearer {token}"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    for item in payload.get("result", []):
        if item.get("script") == service and item.get("class") == cls:
            return item
    raise RuntimeError(f"namespace for {service}/{cls} not found")


def export_object(account_id: str, namespace_id: str, name: str, token: str) -> tuple[int, bytes, dict]:
    query = urllib.parse.urlencode({"durable_object_name": name, "jurisdiction": "none"})
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{account_id}/workers/durable_objects/"
        f"namespaces/{namespace_id}/export?{query}"
    )
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers or {})


def extract_archive(raw: bytes, target: Path) -> Path:
    archive = target / "export.zip"
    archive.write_bytes(raw)
    out = target / "extracted"
    if out.exists():
        import shutil
        shutil.rmtree(out)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(out)
    main = next(p for p in out.rglob("main.sqlite"))
    for side in out.rglob("main.sqlite-wal"):
        wanted = main.parent / "main.sqlite-wal"
        if side != wanted:
            side.rename(wanted)
    return main


def exported_freshness(main: Path, db_path: Path | None, expected: dict) -> tuple[bool, dict]:
    """Freshness judged by identifiers, balances and reconciliation - never by file size."""
    detail: dict = {}
    if not main.exists():
        return False, {"reason": "no main.sqlite in export"}
    conn = sqlite3.connect(str(main))
    conn.row_factory = sqlite3.Row
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"contributions", "receipts", "ledger_entries"} <= tables:
            detail["reason"] = "schema not yet present in exported database"
            detail["tables"] = sorted(tables)
            return False, detail
        contrib = conn.execute(
            "SELECT id, idempotency_key FROM contributions WHERE id = ?", (expected["contribution_id"],)
        ).fetchone()
        detail["contribution_present"] = contrib is not None
        detail["idempotency_key_matches"] = bool(contrib and contrib["idempotency_key"] == expected["idempotency_key"])
        receipts = conn.execute(
            "SELECT COUNT(*) FROM receipts WHERE contribution_id = ?", (expected["contribution_id"],)
        ).fetchone()[0]
        detail["receipts_for_contribution"] = int(receipts)
        rows = conn.execute(
            "SELECT bucket, entry_type, amount_cents, direction FROM ledger_entries WHERE contribution_id = ?",
            (expected["contribution_id"],),
        ).fetchall()
        actual_postings = sorted((r["bucket"], r["entry_type"], int(r["amount_cents"]), r["direction"]) for r in rows)
        detail["ledger_postings_match"] = actual_postings == expected["postings"]
        detail["posting_count"] = len(actual_postings)
    finally:
        conn.close()
    adapter = SqliteTransactionAdapter.open(main)
    try:
        fp = workspace_fingerprint(adapter)
    finally:
        adapter.close()
    detail["balances_match_live_reconcile"] = fp["ledger_bucket_net_cents"] == expected["http_balances"]
    detail["reconciled_exact"] = fp["reconciliation"]["reconciled_exact"] is True
    detail["record_counts"] = fp["record_counts"]
    fresh = (
        detail["contribution_present"]
        and detail["idempotency_key_matches"]
        and detail["receipts_for_contribution"] == expected["receipts"]
        and detail["ledger_postings_match"]
        and detail["balances_match_live_reconcile"]
        and detail["reconciled_exact"]
    )
    return fresh, detail


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="https://pawdividend.elasticbanana.com")
    ap.add_argument("--account-id", required=True)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--wait-seconds", type=float, default=240.0,
                    help="How long to poll the export until identifiers/balances/reconciliation are fresh.")
    ap.add_argument("--poll-seconds", type=float, default=8.0)
    args = ap.parse_args()
    base = args.base_url.rstrip("/")
    checks: list[dict] = []

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"check": name, "passed": bool(ok), "detail": detail})

    token = bearer_token()
    namespace = fetch_namespace(args.account_id, token, "pawdividend", "WorkspaceDurableObject")
    check("namespace found in existing account", namespace.get("use_sqlite") is True, namespace)

    with httpx.Client(base_url=base, timeout=120.0) as client:
        r = client.post("/api/session")
        session_token = client.cookies.get("pawdividend_session")
        check("session created over TLS", r.status_code == 200 and bool(session_token))
        idem = f"phase3-cloud-export-{session_token[:8]}"
        payload = {
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
            "donor_amount_cents": 5000, "idempotency_key": idem, "payment_outcome": "settled",
        }
        r = client.post("/api/donor/contribute", headers={"X-Demo-User-Id": "usr_donor_2"}, json=payload)
        body = r.json() if r.status_code == 200 else {}
        contribution_id = (body.get("contribution") or {}).get("id")
        check("synthetic gift recorded before export", r.status_code == 200 and (body.get("contribution") or {}).get("matched_cents") == 5000, {"contribution_id": contribution_id})
        r = client.get("/api/operator/reconcile", headers={"X-Demo-User-Id": "usr_operator_1"})
        reconcile = r.json()
        http_balances = {
            currency: {b: int(v["net_cents"]) for b, v in sorted(info["buckets"].items())}
            for currency, info in sorted(reconcile.get("by_currency", {}).items())
        }
        check("live reconcile PASS before export", r.status_code == 200 and reconcile.get("reconciled_exact") is True, {"issues": len(reconcile.get("issues", []))})
        # Expected transaction identifiers / postings taken from the live ledger export.
        live = client.get("/api/operator/export/json", headers={"X-Demo-User-Id": "usr_operator_1"}).json()
        postings = sorted(
            (e["bucket"], e["entry_type"], int(e["amount_cents"]), e["direction"])
            for e in live.get("ledger_entries", []) if e.get("contribution_id") == contribution_id
        )
        expected_receipts = sum(1 for x in live.get("receipts", []) if x.get("contribution_id") == contribution_id)
        expected = {
            "contribution_id": contribution_id, "idempotency_key": idem,
            "postings": postings, "receipts": expected_receipts, "http_balances": http_balances,
        }
        check("live ledger has expected postings for the gift", len(postings) >= 3 and expected_receipts == 1, {"posting_count": len(postings), "receipts": expected_receipts})

    # Poll the cold-storage export until it is FRESH by content, not by file size.
    deadline = time.time() + args.wait_seconds
    attempts = 0
    started = time.time()
    raw = b""
    status = 0
    headers = {}
    observations: list[dict] = []
    fresh = False
    final_detail: dict = {}
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        while time.time() < deadline:
            attempts += 1
            status, raw, headers = export_object(args.account_id, namespace["id"], session_token, token)
            obs: dict = {"attempt": attempts, "status": status, "bytes": len(raw)}
            if status == 200 and raw[:2] == b"PK":
                try:
                    main_db = extract_archive(raw, tmp)
                    fresh, final_detail = exported_freshness(main_db, None, expected)
                except Exception as exc:  # incomplete archive or missing schema
                    fresh, final_detail = False, {"reason": f"{type(exc).__name__}: {exc}"}
                obs["fresh"] = fresh
                obs["freshness"] = {k: final_detail.get(k) for k in (
                    "reason", "contribution_present", "idempotency_key_matches", "receipts_for_contribution",
                    "ledger_postings_match", "balances_match_live_reconcile", "reconciled_exact")}
            observations.append(obs)
            if fresh:
                break
            time.sleep(args.poll_seconds)
        waited = round(time.time() - started, 1)
        check("Cloudflare export endpoint returned 200 zip", status == 200 and raw[:2] == b"PK", {"status": status, "bytes": len(raw)})
        check("export freshness confirmed by transaction identifiers, balances and reconciliation (not file size)", fresh, {"attempts": attempts, "waited_seconds": waited, "detail": final_detail})

        result: dict = {"status": status, "export_wait_seconds": waited, "export_attempts": attempts,
                        "freshness_observations": observations[:3] + observations[-1:] if len(observations) > 3 else observations,
                        "expected": expected}
        if fresh:
            fresh_main = tmp / "extracted" / "main.sqlite"
            fresh_main = next(p for p in (tmp / "extracted").rglob("main.sqlite"))
            with zipfile.ZipFile(tmp / "export.zip") as archive:
                names = archive.namelist()
            result["zip_entries"] = names
            check("export contains main.sqlite", any(n.endswith("main.sqlite") for n in names), names)
            complete = any("INCOMPLETE" in n.upper() for n in names)
            bookmark = any("BOOKMARK" in n.upper() for n in names)
            check("export is complete (no INCOMPLETE.txt)", not complete, {"incomplete_marker_present": complete})
            check("export carries BOOKMARK.txt (point-in-time marker)", bookmark, {"bookmark_present": bookmark})
            conn = sqlite3.connect(str(fresh_main))
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            conn.close()
            check("exported database integrity_check ok", integrity == "ok", {"integrity": integrity})
            check("export contains the expected contribution id and idempotency key", final_detail.get("contribution_present") and final_detail.get("idempotency_key_matches"), {"contribution_id": contribution_id})
            check("export contains the expected receipt and ledger postings", final_detail.get("receipts_for_contribution") == expected_receipts and final_detail.get("ledger_postings_match"), {"postings": final_detail.get("posting_count")})
            check("export balances equal live HTTP reconciliation", final_detail.get("balances_match_live_reconcile"), {"http": http_balances})
            adapter = SqliteTransactionAdapter.open(fresh_main)
            try:
                exported_fp = workspace_fingerprint(adapter)
                bundle = export_workspace(adapter)
            finally:
                adapter.close()
            check("exported reconciliation fingerprint PASS", exported_fp["reconciliation"]["reconciled_exact"] is True, exported_fp["reconciliation"])
            restored = restore_workspace(bundle, tmp / "restored_standalone.db")
            check("cloud export restored into standalone SQLite", restored["verification"]["passed"] is True, restored["verification"])
            check("record counts preserved after cloud export/restore", restored["fingerprint"]["record_counts"] == exported_fp["record_counts"], restored["fingerprint"]["record_counts"])
            check("per-currency balances preserved after cloud export/restore", restored["fingerprint"]["ledger_bucket_net_cents"] == exported_fp["ledger_bucket_net_cents"], restored["fingerprint"]["ledger_bucket_net_cents"])
            check("reconciliation PASS on standalone restore of cloud export", restored["fingerprint"]["reconciliation"]["reconciled_exact"] is True, restored["fingerprint"]["reconciliation"])
            diff = compare_fingerprints(bundle["fingerprint"], restored["fingerprint"])
            check("fingerprint comparison reports no mismatches", diff["passed"] is True, diff)
            result.update({
                "zip_bytes": len(raw), "zip_sha256": hashlib.sha256(raw).hexdigest(),
                "record_counts": exported_fp["record_counts"],
                "ledger_bucket_net_cents": exported_fp["ledger_bucket_net_cents"],
                "reconciliation": exported_fp["reconciliation"],
                "http_balances": http_balances,
            })

    passed = sum(1 for c in checks if c["passed"])
    payload_out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "base_url": base,
        "namespace": {"id": namespace["id"], "name": namespace["name"], "use_sqlite": namespace["use_sqlite"]},
        "export_api": "GET /accounts/{account_id}/workers/durable_objects/namespaces/{id}/export?durable_object_name=...&jurisdiction=none",
        "freshness_method": "poll until exported DB contains expected contribution id/idempotency key, receipt, ledger postings, live balances and reconciled_exact (not file size)",
        "checks_passed": passed, "checks_total": len(checks), "checks": checks, "detail": result,
    }
    Path(args.out).write_text(json.dumps(payload_out, indent=1))
    print(f"{passed}/{len(checks)} checks passed -> {args.out}")
    for c in checks:
        if not c["passed"]:
            print("FAILED:", c["check"], json.dumps(c.get("detail"))[:400])


if __name__ == "__main__":
    main()
