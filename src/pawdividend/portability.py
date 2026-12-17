"""Workspace portability: export a workspace through the storage port and verify a restore.

A bundle is a canonical list of SQL statements plus a fingerprint of what the data
means (per-table record counts, per-currency ledger bucket balances and ledger
reconciliation). Restoring into a fresh standalone SQLite database and comparing
fingerprints proves that a workspace taken out of one storage backend arrives intact
in the reference one.

See doc/data-portability.md for the Cloudflare export procedure.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pawdividend.reconciliation import reconcile
from pawdividend.storage import SqliteTransactionAdapter

PORTABILITY_SCHEMA = "pawdividend.workspace_portability.v1"

SNAPSHOT_TABLES: tuple[str, ...] = (
    "users", "organizations", "animals", "funding_needs", "campaigns",
    "contributions", "match_reservations", "ledger_entries", "receipts", "audit_log",
)


def _rows(conn: Any, sql: str, params: tuple[Any, ...] = ()) -> list[Any]:
    return list(conn.execute(sql, params).fetchall())


def workspace_fingerprint(conn: Any) -> dict[str, Any]:
    """Summarise the meaning of a workspace: counts, balances, reconciliation."""
    counts: dict[str, int] = {}
    for table in SNAPSHOT_TABLES:
        row = conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()
        counts[table] = int(row["n"])
    rec = reconcile(conn)
    balances: dict[str, dict[str, int]] = {}
    for currency, info in sorted(rec["by_currency"].items()):
        buckets = info.get("buckets", {})
        balances[currency] = {bucket: int(values.get("net_cents", 0)) for bucket, values in sorted(buckets.items())}
    return {
        "record_counts": counts,
        "ledger_bucket_net_cents": balances,
        "reconciliation": {
            "reconciled_exact": bool(rec.get("reconciled_exact")),
            "invariant_zero_overspend": bool(rec.get("invariant_zero_overspend")),
            "invariant_charitable_net_matches_needs": bool(rec.get("invariant_charitable_net_matches_needs")),
            "overspend_violations": int(rec.get("overspend_violations", 0)),
            "need_overfund_violations": int(rec.get("need_overfund_violations", 0)),
            "issues": len(rec.get("issues", [])),
        },
    }


def export_workspace(conn: Any) -> dict[str, Any]:
    """Export through any storage adapter that exposes ``dump_statements``."""
    if not hasattr(conn, "dump_statements"):
        raise TypeError("Storage adapter cannot export; expected dump_statements().")
    statements = list(conn.dump_statements())
    return {
        "schema": PORTABILITY_SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "backend": getattr(conn, "backend", "unknown"),
        "statement_count": len(statements),
        "statements": statements,
        "fingerprint": workspace_fingerprint(conn),
    }


def restore_workspace(bundle: dict[str, Any], db_path: Path | str) -> dict[str, Any]:
    """Restore a bundle into a fresh standalone SQLite file and verify it."""
    if bundle.get("schema") != PORTABILITY_SCHEMA:
        raise ValueError(f"Unsupported portability bundle schema: {bundle.get('schema')!r}")
    target = Path(db_path)
    if target.exists():
        target.unlink()
    adapter = SqliteTransactionAdapter.open(target)
    adapter.executescript(bundle["statements"])
    adapter.commit()
    try:
        restored = workspace_fingerprint(adapter)
        check = compare_fingerprints(bundle["fingerprint"], restored)
    finally:
        adapter.close()
    return {"db_path": str(target), "fingerprint": restored, "verification": check}


def compare_fingerprints(expected: dict[str, Any], actual: dict[str, Any]) -> dict[str, Any]:
    mismatches: list[str] = []
    for table, count in expected["record_counts"].items():
        if actual["record_counts"].get(table) != count:
            mismatches.append(f"count:{table}:{count}!={actual['record_counts'].get(table)}")
    for currency, buckets in expected["ledger_bucket_net_cents"].items():
        got = actual["ledger_bucket_net_cents"].get(currency, {})
        for bucket, cents in buckets.items():
            if got.get(bucket) != cents:
                mismatches.append(f"balance:{currency}:{bucket}:{cents}!={got.get(bucket)}")
    for flag in ("reconciled_exact", "invariant_zero_overspend", "invariant_charitable_net_matches_needs"):
        if expected["reconciliation"][flag] != actual["reconciliation"][flag]:
            mismatches.append(f"reconciliation:{flag}")
    return {
        "passed": not mismatches,
        "mismatches": mismatches,
        "tables_compared": len(expected["record_counts"]),
        "currencies_compared": len(expected["ledger_bucket_net_cents"]),
    }


def standalone_connection(db_path: Path | str) -> sqlite3.Connection:
    """Open a restored database with the reference standalone reader."""
    from pawdividend.db import connect_db

    return connect_db(Path(db_path))
