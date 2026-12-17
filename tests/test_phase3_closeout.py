"""Phase 3 closeout: Durable Object transactionSync atomicity and fault injection.

Every write operation of a workspace endpoint must be all-or-nothing. A fault injected
at every individual write statement of donations, sponsor matching, refunds, reversals
and campaign settlement must leave record counts, ledger balances and reconciliation
exactly as they were, with no partial postings or duplicates.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pawdividend.app import _workspace_app
from pawdividend.demo_data import reset_demo_database
from pawdividend.intelligence import IntelligenceService
from pawdividend.portability import workspace_fingerprint
from pawdividend.privacy import PrivacyService
from pawdividend.storage import (
    DurableObjectSqlAdapter,
    DurableObjectSqlEmulator,
    SqliteTransactionAdapter,
    StorageError,
)

WRITE_HEADS = {"INSERT", "UPDATE", "DELETE", "REPLACE"}


class _FaultCursor:
    def __init__(self, adapter: "FaultyAdapter", inner) -> None:
        self._adapter = adapter
        self._inner = inner

    def execute(self, sql: str, params=()):
        self._adapter._before_statement(sql)
        return self._inner.execute(sql, params)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


class FaultyAdapter:
    """Delegating adapter that raises a simulated runtime fault after N writes."""

    def __init__(self, inner, fail_after: int | None = None) -> None:
        self._inner = inner
        self.fail_after = fail_after
        self.writes = 0

    def _before_statement(self, sql: str) -> None:
        head = sql.strip().split(None, 1)[0].upper() if sql.strip() else ""
        if head in WRITE_HEADS:
            self.writes += 1
            if self.fail_after is not None and self.writes == self.fail_after:
                raise RuntimeError("injected storage fault")

    def execute(self, sql: str, params=()):
        self._before_statement(sql)
        return self._inner.execute(sql, params)

    def cursor(self):
        return _FaultCursor(self, self._inner.cursor())

    def executemany(self, sql, seq):
        for params in seq:
            self._before_statement(sql)
        return self._inner.executemany(sql, seq)

    def __enter__(self):
        self._inner.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        return self._inner.__exit__(exc_type, exc, tb)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


@pytest.fixture()
def seeded_db(tmp_path: Path) -> Path:
    path = tmp_path / "seed.db"
    reset_demo_database(path, intelligence=IntelligenceService(), privacy=PrivacyService())
    return path


def build_adapter(kind: str, seed: Path):
    """Return (base_adapter, faulty_wrapper). FAULTY wraps the same underlying storage."""
    if kind == "sqlite":
        base = SqliteTransactionAdapter.open(seed)
    else:
        base = DurableObjectSqlAdapter(DurableObjectSqlEmulator())
        reader = SqliteTransactionAdapter.open(seed)
        try:
            statements = reader.dump_statements()
        finally:
            reader.close()
        base.executescript(statements)
        base.commit()
    faulty = FaultyAdapter(base)
    return base, faulty


def fingerprint(base) -> dict:
    # Use a clean adapter view: the wrapper delegates reads; compute via base.
    return workspace_fingerprint(base)


def _client_for(seed: Path, faulty: FaultyAdapter, base):
    app = _workspace_app(seed, IntelligenceService(), PrivacyService(), storage=faulty)
    assert app.state.conn is faulty
    return app


def _run_with_faults(seed: Path, kind: str, request_call, *, expect_reconciled_after_success: bool = True) -> dict:
    base, faulty = build_adapter(kind, seed)
    app = _client_for(seed, faulty, base)
    with TestClient(app) as client:
        before = fingerprint(base)
        results = []
        faulted = 0
        succeeded = False
        for fail_after in range(1, 40):
            faulty.writes = 0
            faulty.fail_after = fail_after
            response = request_call(client)
            if response.status_code == 500:
                faulted += 1
                after = fingerprint(base)
                assert after == before, (
                    f"{kind}: fault after write {fail_after} left partial state\n"
                    f"counts={after['record_counts']} vs {before['record_counts']}\n"
                    f"balances={after['ledger_bucket_net_cents']} vs {before['ledger_bucket_net_cents']}"
                )
                results.append("rolled-back")
                continue
            assert response.status_code in (200, 400, 409, 422), response.text[:300]
            succeeded = True
            after = fingerprint(base)
            if expect_reconciled_after_success:
                if response.status_code == 200:
                    assert after["reconciliation"]["reconciled_exact"] is True, after["reconciliation"]
                    assert after["record_counts"] != before["record_counts"] or after["ledger_bucket_net_cents"] != before["ledger_bucket_net_cents"]
            results.append((response.status_code, after["reconciliation"]))
            break
        assert faulted >= 1, f"no fault point exercised for {kind}: {results}"
        assert succeeded, f"operation never succeeded after {results}"
        return {"faulted_points": faulted, "results": results}


@pytest.mark.parametrize("kind", ["sqlite", "cloudflare_do_emulator"])
def test_interrupted_donation_rolls_back_completely(kind: str, seeded_db: Path) -> None:
    outcome = _run_with_faults(seeded_db, kind, lambda c: c.post(
        "/api/donor/contribute",
        headers={"X-Demo-User-Id": "usr_donor_2"},
        json={"campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
              "donor_amount_cents": 5000, "idempotency_key": f"fault-donation-{kind}",
              "payment_outcome": "settled"},
    ))
    assert outcome["faulted_points"] >= 5


@pytest.mark.parametrize("kind", ["sqlite", "cloudflare_do_emulator"])
def test_interrupted_sponsor_campaign_rolls_back_completely(kind: str, seeded_db: Path) -> None:
    outcome = _run_with_faults(seeded_db, kind, lambda c: c.post(
        "/api/sponsor/campaigns",
        headers={"X-Demo-User-Id": "usr_sponsor_1"},
        json={"sponsor_org_name": "Merdeka Fictional CSR", "title": "Fault injection match pool",
              "currency": "MYR", "jurisdiction_scope": "MY", "eligible_states": ["ALL"],
              "max_match_per_contrib_cents": 5000, "committed_budget_cents": 20000,
              "admin_allowance_cents": 1000, "auto_reversion_consent": True, "duration_days": 14},
    ))
    assert outcome["faulted_points"] >= 3


def _existing_settled_contribution(base) -> str:
    row = base.execute(
        "SELECT id FROM contributions WHERE payment_state = 'settled_payment' AND matched_cents > 0 LIMIT 1"
    ).fetchone()
    assert row is not None
    return row["id"]


@pytest.mark.parametrize("kind", ["sqlite", "cloudflare_do_emulator"])
@pytest.mark.parametrize("operation", ["refund", "reversal"])
def test_interrupted_refund_or_reversal_rolls_back_completely(kind: str, operation: str, seeded_db: Path) -> None:
    # Pre-create a fresh settled contribution outside the fault window, then fault the refund/reversal.
    base, faulty = build_adapter(kind, seeded_db)
    app = _client_for(seeded_db, faulty, base)
    with TestClient(app) as client:
        created = client.post(
            "/api/donor/contribute", headers={"X-Demo-User-Id": "usr_donor_2"},
            json={"campaign_id": "cmp_malaysia_overlooked", "need_id": "need_01", "currency": "MYR",
                  "donor_amount_cents": 5000, "idempotency_key": f"fault-{operation}-setup-{kind}",
                  "payment_outcome": "settled"},
        )
        assert created.status_code == 200
        contribution_id = created.json()["contribution"]["id"]
        before = fingerprint(base)
        faulted = 0
        for fail_after in range(1, 40):
            faulty.writes = 0
            faulty.fail_after = fail_after
            response = client.post(
                f"/api/operator/contributions/{contribution_id}/refund-or-reverse",
                headers={"X-Demo-User-Id": "usr_operator_1"},
                json={"kind": operation, "reason": f"Fault injection {operation}"},
            )
            if response.status_code == 500:
                faulted += 1
                assert fingerprint(base) == before, f"{kind}/{operation}: partial state after write {fail_after}"
                continue
            assert response.status_code == 200, response.text[:300]
            after = fingerprint(base)
            assert after["reconciliation"]["reconciled_exact"] is True
            break
        else:
            pytest.fail("refund/reversal never succeeded")
        assert faulted >= 1


@pytest.mark.parametrize("kind", ["sqlite", "cloudflare_do_emulator"])
def test_interrupted_campaign_settlement_rolls_back_completely(kind: str, seeded_db: Path) -> None:
    outcome = _run_with_faults(seeded_db, kind, lambda c: c.post(
        "/api/operator/campaigns/cmp_malaysia_overlooked/expire-settle",
        headers={"X-Demo-User-Id": "usr_operator_1"},
        json={"grant_authorized": True, "early_close_reason": "Fault injection settlement"},
    ), expect_reconciled_after_success=True)
    assert outcome["faulted_points"] >= 3


def test_run_atomic_uses_transaction_runner_and_rolls_back() -> None:
    emulator = DurableObjectSqlEmulator()
    calls = []

    def fake_transaction_sync(callback):
        """Emulate ctx.storage.transactionSync: rollback when the callback raises."""
        calls.append("begin")
        emulator.begin()
        try:
            callback()
        except BaseException:
            emulator.rollback()
            raise
        emulator.commit()

    adapter = DurableObjectSqlAdapter(emulator, transaction_runner=fake_transaction_sync)
    adapter.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, note TEXT)")

    def failing_operation():
        adapter.execute("INSERT INTO t (id, note) VALUES (1, 'partial')")
        raise RuntimeError("boom mid-transaction")

    with pytest.raises(RuntimeError, match="boom mid-transaction"):
        adapter.run_atomic(failing_operation)
    assert calls == ["begin"]
    assert adapter.execute("SELECT COUNT(*) AS n FROM t").fetchone()["n"] == 0

    result = adapter.run_atomic(lambda: adapter.execute("INSERT INTO t (id, note) VALUES (2, 'kept')").fetchone())
    assert result is None
    assert adapter.execute("SELECT id FROM t").fetchall()[0]["id"] == 2


def test_run_atomic_surfaces_provider_error_as_storage_error() -> None:
    emulator = DurableObjectSqlEmulator()

    def broken_transaction_sync(callback):
        raise RuntimeError("WORKSPACE QUOTA exceeded")

    adapter = DurableObjectSqlAdapter(emulator, transaction_runner=broken_transaction_sync)
    adapter.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
    with pytest.raises(StorageError) as excinfo:
        adapter.run_atomic(lambda: adapter.execute("INSERT INTO t (id) VALUES (1)"))
    assert excinfo.value.integrity is True
