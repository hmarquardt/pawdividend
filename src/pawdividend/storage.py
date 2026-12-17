"""Provider-neutral storage and transaction port for PawDividend workspaces.

Business logic (ledger, receipts, charity admin, eligibility, reconciliation) must
use only the small surface defined here: ``execute``, ``executemany``,
``executescript``, ``cursor``, ``commit``, ``rollback``, ``close`` and the context
manager protocol used by ``with lock, conn:`` blocks.

Two adapters implement the port:

* ``SqliteTransactionAdapter`` — the reference standalone deployment (local SQLite
  file, WAL mode). Unchanged behaviour; still the default.
* ``DurableObjectSqlAdapter`` — bounded Cloudflare spike adapter over a SQLite-backed
  Durable Object's SQL API (``ctx.storage.sql`` in Python Workers). It normalises
  transaction-control statements and provider errors, and it works locally against
  ``DurableObjectSqlEmulator``, which exposes only the Durable Object SQL surface.

See doc/data-portability.md and doc/cloudflare-compatibility-spike.md.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

STORAGE_BACKENDS = ("sqlite", "cloudflare_do_emulator")
STORAGE_BACKEND_ENV = "PAWDIVIDEND_STORAGE_BACKEND"


class StorageError(RuntimeError):
    """Provider-neutral storage failure.

    ``integrity`` is true for constraint violations (quota triggers, UNIQUE,
    FOREIGN KEY) so callers do not need to know the provider's exception types.
    """

    def __init__(self, message: str, *, integrity: bool = False) -> None:
        super().__init__(message)
        self.integrity = integrity


def resolve_storage_backend(explicit: str | None = None) -> str:
    """Resolve and validate the requested storage backend (default: sqlite)."""
    import os

    backend = (explicit or os.environ.get(STORAGE_BACKEND_ENV) or "sqlite").strip().lower()
    if backend not in STORAGE_BACKENDS:
        raise ValueError(
            f"Unknown storage backend {backend!r}. Expected one of: {', '.join(STORAGE_BACKENDS)}."
        )
    return backend


def make_lock() -> Any:
    """Return a re-entrant lock, or a no-op lock when threads are unavailable.

    Python Workers isolates are single-threaded; a Durable Object serialises every
    request, so a no-op lock keeps the same code path there. Local SQLite keeps the
    real lock for the threaded server.
    """
    try:
        import threading

        return threading.RLock()
    except Exception:  # pragma: no cover - Workers-only fallback
        return _NoOpLock()


class _NoOpLock:
    def __enter__(self) -> "_NoOpLock":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def split_sql_statements(script: str) -> list[str]:
    """Split a SQL script into individual statements.

    Understands single-quoted strings, ``--`` and ``/* */`` comments, and
    ``BEGIN ... END;`` trigger bodies. It does not aim to parse arbitrary SQL; the
    schemas and dumps this project produces use only those constructs.
    """
    statements: list[str] = []
    buf: list[str] = []
    words: list[str] = []
    pending: list[str] = []
    in_single = False
    in_line_comment = False
    in_block_comment = False
    begin_depth = 0
    i, n = 0, len(script)

    def flush_word() -> None:
        nonlocal begin_depth
        if not pending:
            return
        word = "".join(pending).upper()
        pending.clear()
        words.append(word)
        if word == "BEGIN" and "TRIGGER" in words[:4]:
            begin_depth = max(begin_depth, 1)
        elif word == "BEGIN" and begin_depth:
            begin_depth += 1
        elif word == "END" and begin_depth:
            begin_depth -= 1

    while i < n:
        ch = script[i]
        nxt = script[i + 1] if i + 1 < n else ""
        if in_line_comment:
            buf.append(ch)
            if ch == "\n":
                in_line_comment = False
            i += 1
            continue
        if in_block_comment:
            buf.append(ch)
            if ch == "*" and nxt == "/":
                buf.append("/")
                in_block_comment = False
                i += 2
                continue
            i += 1
            continue
        if in_single:
            buf.append(ch)
            if ch == "'":
                if nxt == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_single = False
            i += 1
            continue
        if ch == "-" and nxt == "-":
            in_line_comment = True
            buf.append("--")
            i += 2
            continue
        if ch == "/" and nxt == "*":
            in_block_comment = True
            buf.append("/*")
            i += 2
            continue
        if ch == "'":
            in_single = True
            buf.append(ch)
            i += 1
            continue
        if ch.isalpha() or ch == "_":
            pending.append(ch)
            buf.append(ch)
            i += 1
            continue
        flush_word()
        if ch == ";":
            buf.append(ch)
            i += 1
            if begin_depth == 0:
                stmt = "".join(buf).strip()
                if stmt and stmt != ";":
                    statements.append(stmt)
                buf = []
                words = []
            continue
        buf.append(ch)
        i += 1
    flush_word()
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


WORKSPACE_TABLE_ORDER: tuple[str, ...] = (
    "users", "organizations", "animals", "funding_needs", "campaigns",
    "contributions", "match_reservations", "ledger_entries", "receipts", "audit_log",
)


def _sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return "X'" + bytes(value).hex() + "'"
    return "'" + str(value).replace("'", "''") + "'"


def portable_dump_statements(conn: sqlite3.Connection) -> list[str]:
    """Deterministic, restore-safe SQL dump of a workspace database.

    Order: tables (foreign-key-friendly order), rows, indexes, triggers. Internal
    SQLite and Cloudflare tables (``sqlite_%``, ``__cf_%``) are excluded.
    """
    master = list(conn.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE sql IS NOT NULL "
        "AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '__cf_%'"
    ).fetchall())
    tables = {row[1]: row[2] for row in master if row[0] == "table"}
    indexes = sorted((row[1], row[2]) for row in master if row[0] == "index")
    triggers = sorted((row[1], row[2]) for row in master if row[0] == "trigger")
    ordered = [t for t in WORKSPACE_TABLE_ORDER if t in tables]
    ordered += sorted(t for t in tables if t not in WORKSPACE_TABLE_ORDER)
    statements = [tables[t] for t in ordered]
    for table in ordered:
        cur = conn.execute(f'SELECT * FROM "{table}" ORDER BY rowid')
        cols = [d[0] for d in cur.description]
        col_list = ", ".join(f'"{c}"' for c in cols)
        for row in cur.fetchall():
            values = ", ".join(_sql_literal(v) for v in row)
            statements.append(f'INSERT INTO "{table}" ({col_list}) VALUES ({values});')
    statements.extend(sql for _, sql in indexes)
    statements.extend(sql for _, sql in triggers)
    # sqlite_master stores DDL without a trailing semicolon; make every statement
    # self-delimiting so a newline-joined script splits back into the same list.
    return [s.strip() if s.strip().endswith(";") else s.strip() + ";" for s in statements]


def _is_transaction_control(sql: str) -> str | None:
    """Return BEGIN/COMMIT/ROLLBACK when the statement only controls a transaction."""
    head = sql.strip().split(None, 1)[0].upper() if sql.strip() else ""
    if head in {"BEGIN", "COMMIT", "END", "ROLLBACK"}:
        return "BEGIN" if head == "BEGIN" else ("ROLLBACK" if head == "ROLLBACK" else "COMMIT")
    return None


class SqliteTransactionAdapter:
    """Reference adapter over a local sqlite3 connection (standalone deployment)."""

    backend = "sqlite"

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    @classmethod
    def open(cls, db_path: Path | str) -> "SqliteTransactionAdapter":
        from pawdividend.db import connect_db

        return cls(connect_db(Path(db_path)))

    def execute(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, tuple(params))

    def executemany(self, sql: str, seq: Iterable[Iterable[Any]]) -> sqlite3.Cursor:
        return self._conn.executemany(sql, [tuple(p) for p in seq])

    def executescript(self, script: str | Sequence[str]) -> None:
        statements = [script] if isinstance(script, str) else list(script)
        for chunk in statements:
            for stmt in split_sql_statements(chunk):
                self._conn.execute(stmt)

    def cursor(self) -> sqlite3.Cursor:
        return self._conn.cursor()

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()

    def dump_statements(self) -> list[str]:
        """Canonical SQL statements for the whole workspace (see portable_dump_statements)."""
        return portable_dump_statements(self._conn)

    def raw_connection(self) -> sqlite3.Connection:
        """Escape hatch for standalone-only tooling (tests, sqlite3 CLI export)."""
        return self._conn

    def __enter__(self) -> "SqliteTransactionAdapter":
        self._conn.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb) -> Any:
        return self._conn.__exit__(exc_type, exc, tb)


class _DoRow(dict):
    """Dict-row that behaves like sqlite3.Row: key access, positional access and
    value iteration (``for value in row`` yields column values, not keys)."""

    def __getitem__(self, key: Any) -> Any:
        if isinstance(key, int):
            return list(self.values())[key]
        return super().__getitem__(key)

    def __iter__(self) -> Iterator[Any]:  # type: ignore[override]
        return iter(list(self.values()))


class _DoCursor:
    """Minimal DB-API-style cursor over a list of Durable Object result rows."""

    def __init__(self, rows: list[dict[str, Any]] | None = None, adapter: "DurableObjectSqlAdapter | None" = None) -> None:
        self._rows: list[_DoRow] = [_DoRow(r) for r in (rows or [])]
        self._index = 0
        self._adapter = adapter

    def execute(self, sql: str, params: Iterable[Any] = ()) -> "_DoCursor":
        rows = self._adapter._run(sql, tuple(params)) if self._adapter is not None else []
        self._rows = [_DoRow(r) for r in rows]
        self._index = 0
        return self

    def executemany(self, sql: str, seq: Iterable[Iterable[Any]]) -> "_DoCursor":
        if self._adapter is not None:
            self._adapter.executemany(sql, seq)
        self._rows = []
        self._index = 0
        return self

    def fetchone(self) -> _DoRow | None:
        if self._index >= len(self._rows):
            return None
        row = self._rows[self._index]
        self._index += 1
        return row

    def fetchall(self) -> list[_DoRow]:
        remaining = self._rows[self._index:]
        self._index = len(self._rows)
        return remaining

    def __iter__(self) -> Iterator[_DoRow]:
        return iter(self.fetchall())

    def close(self) -> None:
        self._rows = []
        self._index = 0


def _integrity_like(message: str) -> bool:
    upper = message.upper()
    return any(token in upper for token in ("WORKSPACE QUOTA", "UNIQUE", "FOREIGN KEY", "CHECK CONSTRAINT", "NOT NULL"))


class DurableObjectSqlAdapter:
    """Spike adapter over a SQLite-backed Durable Object SQL API (``ctx.storage.sql``).

    Accepts any object with ``exec(query, *bindings) -> cursor`` where the cursor
    exposes ``to_array()`` returning dictionaries. ``DurableObjectSqlEmulator``
    implements that surface locally. Transaction-control statements found in the
    business code (``BEGIN IMMEDIATE`` and the implicit ``with conn:`` commit) are
    normalised here: the adapter begins/commits when the underlying object supports
    it, and otherwise treats each statement as atomic (real Durable Objects serialise
    per object and commit each ``sql.exec``).
    """

    backend = "cloudflare_durable_object"

    def __init__(self, sql: Any, transaction_runner: Any = None) -> None:
        self._sql = sql
        # Real Durable Objects: ``ctx.storage.transactionSync`` (a JS function taking a
        # synchronous callback). The Worker entry wires it here so every endpoint call
        # runs as one all-or-nothing transaction (Phase 3 closeout).
        self._transaction_runner = transaction_runner

    def _raw_exec(self, query: str, bindings: tuple[Any, ...]) -> list[dict[str, Any]]:
        try:
            result = self._sql.exec(query, *bindings)
        except StorageError:
            raise
        except Exception as exc:  # provider (JS) error → neutral error
            message = str(exc) or type(exc).__name__
            raise StorageError(message, integrity=_integrity_like(message)) from exc
        if result is None:
            return []
        rows = result.to_array() if hasattr(result, "to_array") else result
        return [dict(row) for row in rows]

    @staticmethod
    def _js_callback(fn: Any) -> Any:
        """Convert a Python callable to something a JS function can call synchronously."""
        try:  # Pyodide in Workers
            from pyodide.ffi import create_proxy  # type: ignore[import-not-found]

            return create_proxy(fn)
        except Exception:  # standalone tests pass plain Python callables
            return fn

    def run_atomic(self, operation: Any) -> Any:
        """Run ``operation`` as one synchronous all-or-nothing transaction.

        * Real Durable Object: wrapped in ``ctx.storage.transactionSync`` — any exception
          rolls every write in the operation back, then the original error is re-raised.
        * Emulator: uses the explicit begin/commit/rollback hooks, giving the same
          semantics for local tests.
        * SQLite adapter: business code manages its own BEGIN IMMEDIATE transaction.
        """
        if self._transaction_runner is None:
            self._begin()
            try:
                result = operation()
            except BaseException:
                self._rollback()
                raise
            self._commit()
            return result
        holder: dict[str, Any] = {}

        def _callback() -> None:
            try:
                holder["value"] = operation()
            except BaseException as exc:  # propagate to JS so transactionSync rolls back
                holder["error"] = exc
                raise
            return None

        try:
            self._transaction_runner(self._js_callback(_callback))
        except Exception as exc:
            if "error" in holder:
                raise holder["error"]
            message = str(exc) or type(exc).__name__
            raise StorageError(message, integrity=_integrity_like(message)) from exc
        return holder.get("value")

    def _begin(self) -> None:
        if hasattr(self._sql, "begin"):
            self._sql.begin()

    def _commit(self) -> None:
        if hasattr(self._sql, "commit"):
            self._sql.commit()

    def _rollback(self) -> None:
        if hasattr(self._sql, "rollback"):
            self._sql.rollback()

    def _run(self, sql: str, bindings: tuple[Any, ...]) -> list[dict[str, Any]]:
        statements = split_sql_statements(sql)
        if not statements:
            return []
        rows: list[dict[str, Any]] = []
        for index, stmt in enumerate(statements):
            control = _is_transaction_control(stmt)
            if control == "BEGIN":
                self._begin()
                continue
            if control == "COMMIT":
                self._commit()
                continue
            if control == "ROLLBACK":
                self._rollback()
                continue
            last = index == len(statements) - 1
            rows = self._raw_exec(stmt, bindings if last else ())
        return rows

    def execute(self, sql: str, params: Iterable[Any] = ()) -> _DoCursor:
        return _DoCursor(self._run(sql, tuple(params)), self)

    def executemany(self, sql: str, seq: Iterable[Iterable[Any]]) -> _DoCursor:
        for params in seq:
            self._run(sql, tuple(params))
        return _DoCursor([])

    def executescript(self, script: str | Sequence[str]) -> None:
        statements = [script] if isinstance(script, str) else list(script)
        for chunk in statements:
            for stmt in split_sql_statements(chunk):
                control = _is_transaction_control(stmt)
                if control == "BEGIN":
                    self._begin()
                elif control == "COMMIT":
                    self._commit()
                elif control == "ROLLBACK":
                    self._rollback()
                else:
                    self._raw_exec(stmt, ())

    def cursor(self) -> _DoCursor:
        return _DoCursor([], self)

    def commit(self) -> None:
        self._commit()

    def rollback(self) -> None:
        self._rollback()

    def close(self) -> None:
        if hasattr(self._sql, "close"):
            self._sql.close()

    def dump_statements(self) -> list[str]:
        if hasattr(self._sql, "dump_statements"):
            return list(self._sql.dump_statements())
        raise StorageError(
            "This Durable Object SQL surface cannot dump itself; use the Cloudflare "
            "export API (cf durable-objects export) as described in doc/data-portability.md."
        )

    def __enter__(self) -> "DurableObjectSqlAdapter":
        self._begin()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is not None:
            self._rollback()
        else:
            self._commit()
        return False


class _DoResult:
    """Result object shaped like a Durable Object SQL cursor (``to_array()``)."""

    def __init__(self, rows: list[dict[str, Any]]) -> None:
        self._rows = rows

    def to_array(self) -> list[dict[str, Any]]:
        return list(self._rows)

    def one(self) -> dict[str, Any]:
        if not self._rows:
            raise IndexError("no rows")
        return self._rows[0]


class DurableObjectSqlEmulator:
    """In-process emulation of the SQLite-backed Durable Object SQL surface.

    Deliberately narrow: callers get ``exec(query, *bindings)`` returning rows only
    through ``to_array()``/``one()``. No DB-API helpers, no ``iterdump`` on the
    public surface. Used by tests and the export/restore roundtrip to prove the
    business layer speaks only to the Durable Object shape. Transaction hooks
    (``begin``/``commit``/``rollback``) emulate the adapter contract; a real Durable
    Object serialises per object instead (see doc/cloudflare-compatibility-spike.md).
    """

    backend = "durable_object_emulator"

    def __init__(self, db_path: str | Path | None = None) -> None:
        target = str(db_path) if db_path is not None else ":memory:"
        self._conn = sqlite3.connect(target, check_same_thread=False, isolation_level=None)
        self._conn.execute("PRAGMA foreign_keys=ON;")
        self.statements_executed = 0
        self._in_transaction = False

    def exec(self, query: str, *bindings: Any) -> _DoResult:
        statements = split_sql_statements(query) or [query]
        rows: list[dict[str, Any]] = []
        for index, stmt in enumerate(statements):
            params = tuple(bindings) if len(statements) == 1 else ()
            cur = self._conn.execute(stmt, params)
            self.statements_executed += 1
            if cur.description:
                cols = [d[0] for d in cur.description]
                fetched = cur.fetchall() if index == len(statements) - 1 else []
                rows = [dict(zip(cols, row)) for row in fetched]
            else:
                rows = []
        return _DoResult(rows)

    def begin(self) -> None:
        if not self._in_transaction:
            self._conn.execute("BEGIN")
            self._in_transaction = True

    def commit(self) -> None:
        if self._in_transaction:
            self._conn.commit()
            self._in_transaction = False

    def rollback(self) -> None:
        if self._in_transaction:
            self._conn.rollback()
            self._in_transaction = False

    def close(self) -> None:
        self._conn.close()

    def dump_statements(self) -> list[str]:
        """Emulator-only export hook standing in for the Cloudflare export API."""
        return portable_dump_statements(self._conn)
