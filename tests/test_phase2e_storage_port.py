"""Phase 2E storage-port, Durable Object adapter and workspace portability tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pawdividend.app import create_app
from pawdividend.portability import (
    PORTABILITY_SCHEMA,
    compare_fingerprints,
    export_workspace,
    restore_workspace,
    workspace_fingerprint,
)
from pawdividend.storage import (
    STORAGE_BACKEND_ENV,
    DurableObjectSqlAdapter,
    DurableObjectSqlEmulator,
    SqliteTransactionAdapter,
    StorageError,
    make_lock,
    resolve_storage_backend,
    split_sql_statements,
)

TRIGGER = (
    "CREATE TRIGGER cap_t BEFORE INSERT ON t "
    "WHEN (SELECT count(*) FROM t) >= 1 "
    "BEGIN SELECT RAISE(ABORT, 'workspace quota'); END;"
)


def test_split_sql_handles_trigger_bodies_quotes_and_comments() -> None:
    script = (
        "CREATE TABLE t (id TEXT PRIMARY KEY, note TEXT) STRICT;\n"
        "-- a comment; with a semicolon\n"
        "INSERT INTO t VALUES ('a;b', 'it''s; fine');\n"
        + TRIGGER
        + "\n/* block; comment */\nSELECT * FROM t;\n"
    )
    statements = split_sql_statements(script)
    assert len(statements) == 4
    assert statements[0].startswith("CREATE TABLE t")
    assert "'it''s; fine'" in statements[1]
    assert "BEGIN SELECT RAISE" in statements[2] and statements[2].rstrip().endswith("END;")
    assert "SELECT * FROM t;" in statements[3]


def test_resolve_storage_backend_defaults_env_and_rejects_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(STORAGE_BACKEND_ENV, raising=False)
    assert resolve_storage_backend() == "sqlite"
    assert resolve_storage_backend("cloudflare_do_emulator") == "cloudflare_do_emulator"
    monkeypatch.setenv(STORAGE_BACKEND_ENV, "cloudflare_do_emulator")
    assert resolve_storage_backend() == "cloudflare_do_emulator"
    with pytest.raises(ValueError):
        resolve_storage_backend("postgres")


def test_make_lock_is_reentrant_context_manager() -> None:
    lock = make_lock()
    with lock:
        with lock:
            assert lock is not None


def test_sqlite_and_durable_object_adapters_share_row_semantics() -> None:
    emulator = DurableObjectSqlEmulator()
    do_adapter = DurableObjectSqlAdapter(emulator)
    sqlite_adapter = SqliteTransactionAdapter.open(":memory:")
    try:
        for adapter in (sqlite_adapter, do_adapter):
            adapter.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, label TEXT)")
            adapter.execute("INSERT INTO t (id, label) VALUES (?, ?)", (1, "one"))
            adapter.execute("INSERT INTO t (id, label) VALUES (?, ?)", (2, "two"))
            adapter.commit()
            row = adapter.execute("SELECT id, label FROM t WHERE id = ?", (2,)).fetchone()
            assert row["label"] == "two"
            assert row[0] == 2
            assert dict(row) == {"id": 2, "label": "two"}
            rows = adapter.execute("SELECT id, label FROM t ORDER BY id").fetchall()
            assert [tuple(r) for r in rows] == [(1, "one"), (2, "two")]
            cur = adapter.cursor()
            cur.execute("SELECT COUNT(*) AS n FROM t")
            assert cur.fetchone()["n"] == 2
    finally:
        sqlite_adapter.close()
    # The emulated Durable Object result exposes only to_array()/one().
    result = emulator.exec("SELECT label FROM t WHERE id = 1")
    assert result.to_array() == [{"label": "one"}]
    assert result.one()["label"] == "one"
    assert not hasattr(result, "fetchall")


def test_durable_object_adapter_normalises_transaction_control_and_quota_errors() -> None:
    emulator = DurableObjectSqlEmulator()
    adapter = DurableObjectSqlAdapter(emulator)
    adapter.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, note TEXT)")
    adapter.execute(
        "CREATE TRIGGER cap_t BEFORE INSERT ON t WHEN (SELECT count(*) FROM t) >= 1 "
        "BEGIN SELECT RAISE(ABORT, 'workspace quota'); END;"
    )
    adapter.execute("INSERT INTO t (id, note) VALUES (1, 'first')")
    with pytest.raises(StorageError) as excinfo:
        adapter.execute("INSERT INTO t (id, note) VALUES (2, 'second')")
    assert excinfo.value.integrity is True
    assert "workspace quota" in str(excinfo.value)
    with pytest.raises(RuntimeError):
        with adapter:
            adapter.execute("DELETE FROM t")
            raise RuntimeError("boom")
    assert adapter.execute("SELECT COUNT(*) AS n FROM t").fetchone()["n"] == 1
    cur = adapter.cursor()
    cur.execute("BEGIN IMMEDIATE")
    cur.execute("UPDATE t SET note = 'updated' WHERE id = 1")
    adapter.commit()
    assert adapter.execute("SELECT note FROM t WHERE id = 1").fetchone()["note"] == "updated"
    assert adapter.dump_statements()


def test_compare_fingerprints_reports_mismatches() -> None:
    base = {
        "record_counts": {"users": 2},
        "ledger_bucket_net_cents": {"MYR": {"charitable_restricted": 100}},
        "reconciliation": {
            "reconciled_exact": True,
            "invariant_zero_overspend": True,
            "invariant_charitable_net_matches_needs": True,
        },
    }
    assert compare_fingerprints(base, base)["passed"] is True
    broken = {
        "record_counts": {"users": 1},
        "ledger_bucket_net_cents": {"MYR": {"charitable_restricted": 99}},
        "reconciliation": {**base["reconciliation"], "reconciled_exact": False},
    }
    result = compare_fingerprints(base, broken)
    assert result["passed"] is False
    assert any(m.startswith("count:users") for m in result["mismatches"])
    assert any(m.startswith("balance:MYR:charitable_restricted") for m in result["mismatches"])
    assert "reconciliation:reconciled_exact" in result["mismatches"]


def test_workspace_runs_on_durable_object_backend_and_exports_to_standalone(tmp_path: Path) -> None:
    app = create_app(tmp_path / "do.db", storage_backend="cloudflare_do_emulator")
    with TestClient(app, headers={"X-Sandbox-Intent": "demo"}) as client:
        assert client.post("/api/session").status_code == 200
        response = client.post(
            "/api/donor/contribute",
            headers={"X-Demo-User-Id": "usr_donor_2"},
            json={
                "campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
                "donor_amount_cents": 5000, "idempotency_key": "phase2e-port-1", "payment_outcome": "settled",
            },
        )
        assert response.status_code == 200
        assert response.json()["contribution"]["matched_cents"] == 5000
        reconcile = client.get("/api/operator/reconcile", headers={"X-Demo-User-Id": "usr_operator_1"})
        assert reconcile.status_code == 200
        assert reconcile.json()["reconciled_exact"] is True
        workspace_app = next(iter(app.state.workspaces.sessions.values())).app
        adapter = workspace_app.state.conn
        assert isinstance(adapter, DurableObjectSqlAdapter)
        bundle = export_workspace(adapter)
    assert bundle["schema"] == PORTABILITY_SCHEMA
    assert bundle["backend"] == "cloudflare_durable_object"
    assert bundle["fingerprint"]["reconciliation"]["reconciled_exact"] is True
    assert bundle["fingerprint"]["record_counts"]["ledger_entries"] > 0

    restored = restore_workspace(bundle, tmp_path / "restored.db")
    assert restored["verification"]["passed"] is True
    assert restored["fingerprint"] == bundle["fingerprint"]
    db = workspace_fingerprint(SqliteTransactionAdapter.open(tmp_path / "restored.db"))
    assert db == bundle["fingerprint"]


def test_phase_2e_documents_and_references() -> None:
    from pawdividend.config import PROJECT_ROOT

    portability = (PROJECT_ROOT / "doc/data-portability.md").read_text()
    assert "cf durable-objects export" in portability
    assert "BOOKMARK.txt" in portability and "INCOMPLETE.txt" in portability
    assert "unverified" in portability.lower()
    adr = (PROJECT_ROOT / "doc/adr-0002-hosting-and-runtime-architecture.md").read_text()
    assert "doc/data-portability.md" in adr
    deployment = (PROJECT_ROOT / "doc/deployment.md").read_text()
    assert "doc/data-portability.md" in deployment
    assert "PAWDIVIDEND_STORAGE_BACKEND" in deployment
    hosting = (PROJECT_ROOT / "doc/hosting-recommendation.md").read_text()
    assert "SUPERSEDED" in hosting and "cloudflare-compatibility-spike" in hosting
    spike = (PROJECT_ROOT / "doc/cloudflare-compatibility-spike.md").read_text()
    for token in ("Per object", "Freshness", "beta", "defer", "D1", "Containers"):
        assert token.lower() in spike.lower(), token
    worker = (PROJECT_ROOT / "deploy/cloudflare/worker.py").read_text()
    assert "SPIKE" in worker and "DurableObjectSqlAdapter" in worker
    wrangler = (PROJECT_ROOT / "deploy/cloudflare/wrangler.jsonc").read_text()
    assert "python_workers" in wrangler and "new_sqlite_classes" in wrangler
    assert "account_id" not in wrangler and "api_token" not in wrangler


def test_default_storage_backend_remains_sqlite(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(STORAGE_BACKEND_ENV, raising=False)
    assert resolve_storage_backend() == "sqlite"
