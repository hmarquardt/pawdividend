"""Phase 3: export a real Cloudflare Durable Object database and restore it into the
standalone SQLite implementation.

Uses the Cloudflare API export endpoint (beta):
  GET /accounts/{account_id}/workers/durable_objects/namespaces/{namespace}/export
      ?durable_object_name=<session-token>

Reads the bearer token from the local wrangler OAuth config or CLOUDFLARE_API_TOKEN;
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="https://pawdividend.elasticbanana.com")
    ap.add_argument("--account-id", required=True)
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--wait-seconds", type=float, default=200.0,
                    help="How long to poll the export while the Durable Object drains to cold storage.")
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
        payload = {
            "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
            "donor_amount_cents": 5000, "idempotency_key": f"phase3-cloud-export-{session_token[:8]}",
            "payment_outcome": "settled",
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

    # Cloudflare export reads durable (cold) storage. The Durable Object must first
    # become idle/evicted so its SQLite state is flushed; export does not wake it.
    deadline = time.time() + args.wait_seconds
    attempts = 0
    started = time.time()
    raw = b""
    status = 0
    headers = {}
    freshness: list[dict] = []
    while time.time() < deadline:
        attempts += 1
        status, raw, headers = export_object(args.account_id, namespace["id"], session_token, token)
        populated = False
        preview = {"attempt": attempts, "status": status, "bytes": len(raw)}
        if status == 200 and raw[:2] == b"PK":
            with zipfile.ZipFile(io.BytesIO(raw)) as probe:
                info = {i.filename: i.file_size for i in probe.infolist()}
                wal = next((v for k, v in info.items() if k.endswith("main.sqlite-wal")), 0)
            preview["entries"] = info
            populated = wal > 64
        freshness.append(preview)
        if populated:
            break
        time.sleep(args.poll_seconds)
    waited = round(time.time() - started, 1)
    check("Cloudflare export endpoint returned 200 zip", status == 200 and raw[:2] == b"PK", {"status": status, "bytes": len(raw), "content_type": headers.get("Content-Type")})
    check("export becomes populated once the Durable Object is idle (cold-storage freshness)", freshness and freshness[-1].get("entries") is not None and next((v for k, v in freshness[-1]["entries"].items() if k.endswith("main.sqlite-wal")), 0) > 64, {"attempts": attempts, "waited_seconds": waited, "first_attempt": freshness[0] if freshness else None})

    result: dict = {"status": status, "export_wait_seconds": waited, "export_attempts": attempts, "freshness_observations": freshness[:4]}
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        zip_path = tmp / "export.zip"
        zip_path.write_bytes(raw)
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
            result["zip_entries"] = names
            check("export contains main.sqlite", any(n.endswith("main.sqlite") for n in names), names)
            complete = any("INCOMPLETE" in n.upper() for n in names)
            bookmark = any("BOOKMARK" in n.upper() for n in names)
            check("export is complete (no INCOMPLETE.txt)", not complete, {"incomplete_marker_present": complete})
            check("export carries BOOKMARK.txt (point-in-time marker)", bookmark, {"bookmark_present": bookmark})
            archive.extractall(tmp / "extracted")
        extracted = tmp / "extracted"
        main = next(p for p in extracted.rglob("main.sqlite"))
        for side in extracted.rglob("main.sqlite-wal"):
            target = main.parent / "main.sqlite-wal"
            if side != target:
                side.rename(target)
        conn = sqlite3.connect(str(main))
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        conn.close()
        check("exported database integrity_check ok", integrity == "ok", {"integrity": integrity, "tables": tables})
        check("exported database is the seeded workspace (has users/contributions/ledger_entries)", {"users", "contributions", "ledger_entries"} <= set(tables))
        adapter = SqliteTransactionAdapter.open(main)
        try:
            exported_fp = workspace_fingerprint(adapter)
            bundle = export_workspace(adapter)
        finally:
            adapter.close()
        restored = restore_workspace(bundle, tmp / "restored_standalone.db")
        check("cloud export restored into standalone SQLite", restored["verification"]["passed"] is True, restored["verification"])
        check("record counts preserved after cloud export/restore", restored["fingerprint"]["record_counts"] == exported_fp["record_counts"], restored["fingerprint"]["record_counts"])
        check("per-currency balances preserved after cloud export/restore", restored["fingerprint"]["ledger_bucket_net_cents"] == exported_fp["ledger_bucket_net_cents"], restored["fingerprint"]["ledger_bucket_net_cents"])
        check("reconciliation PASS on standalone restore of cloud export", restored["fingerprint"]["reconciliation"]["reconciled_exact"] is True, restored["fingerprint"]["reconciliation"])
        check("cloud export matches live HTTP reconciliation", exported_fp["ledger_bucket_net_cents"] == http_balances, {"exported": exported_fp["ledger_bucket_net_cents"], "http": http_balances})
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
        "export_api": "GET /accounts/{account_id}/workers/durable_objects/namespaces/{id}/export?durable_object_name=...",
        "checks_passed": passed, "checks_total": len(checks), "checks": checks, "detail": result,
    }
    Path(args.out).write_text(json.dumps(payload_out, indent=1))
    print(f"{passed}/{len(checks)} checks passed -> {args.out}")
    for c in checks:
        if not c["passed"]:
            print("FAILED:", c["check"], json.dumps(c.get("detail"))[:400])


if __name__ == "__main__":
    main()
