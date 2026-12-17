# Cloudflare compatibility spike — Python Workers + FastAPI + SQLite Durable Objects

**Status: bounded spike, 2026-12-17. Not deployed. No Cloudflare resource created, no TypeScript rewrite.** This supersedes the Fly.io recommendation in `doc/hosting-recommendation.md`. The standalone FastAPI + SQLite deployment remains the reference implementation, the default, and a supported deployment for anyone outside Cloudflare.

## Decision

| Path | Verdict |
|---|---|
| **Python Worker + FastAPI ASGI + one SQLite-backed Durable Object per workspace** | **Preferred host for `pawdividend.elasticbanana.com` once the blockers below are closed in an approved deployment phase.** Storage is isolated behind `src/pawdividend/storage.py`; business logic is unchanged |
| Standalone FastAPI + SQLite (`requirements-serving.txt`, `Dockerfile`) | **Preserved** — default backend (`PAWDIVIDEND_STORAGE_BACKEND=sqlite`), independent of Cloudflare |
| Cloudflare Containers | **Contingency only** — use if a Workers blocker proves unresolvable; runs the existing `Dockerfile` unchanged |
| D1 | **Not chosen** — evaluated below; does not fit per-workspace isolation or interactive ledger transactions |
| Fly.io | Superseded (kept documented as fallback) |

## What is verified from Cloudflare documentation (retrieved 2026-12-17)

| Fact | Source |
|---|---|
| FastAPI is supported in Python Workers through the Workers ASGI server: `from workers import asgi; Default = asgi.entrypoint(app)`, `compatibility_flags: ["python_workers"]`, `compatibility_date` 2026-12-17; static frontends via Workers Static Assets with `run_worker_first: true`; package management with `uv` + `pywrangler` | Cloudflare Workers docs, FastAPI in Python Workers (updated 2026-08-28) |
| Python Workers are generally available; packages such as FastAPI, Pydantic and LangChain are supported; standard-library coverage is partial and not every C/Rust extension is installable | Cloudflare blog, Python Workers GA; Python Workers overview |
| Durable Objects can be written in Python (`class X(DurableObject)`, `ctx.storage.sql.exec(...)`, `new_sqlite_classes` migration) | Durable Objects changelog 2025-05-16 |
| SQLite-backed Durable Objects are GA (since 2025-04-07) and recommended for all new namespaces; the SQL API is `ctx.storage.sql.exec()`; each method is atomic; per-object storage up to 10 GB; `transactionSync` is the explicit transaction API (statements on `ctx.storage` inside it join the transaction) | Durable Objects docs, SQLite-backed Durable Object Storage (updated 2026-12-08) |
| Cloudflare CLI (`cf`) 1.0 GA on **2026-12-08** replaces Wrangler as the default CLI, exposes 2,900+ API commands with `--dry-run`, and adds **`cf durable-objects export`** to download one SQLite-backed Durable Object's database as a SQLite file **without waking the object** | Cloudflare changelog, 2026-12-08 |
| Export REST endpoint `GET /accounts/{account_id}/workers/durable_objects/namespaces/{id}/export` returns a zip of `main.sqlite` + `main.sqlite-wal` (plus `BOOKMARK.txt`, or `INCOMPLETE.txt` if history was unreadable); select by `durable_object_id` or `durable_object_name` (+ `jurisdiction`); optional `bookmark` or `timestamp` ≤30 days old; `409` bookmark not durable yet; `503` too many exports in progress | Cloudflare API reference, Export a Durable Object's SQLite database |
| `cf durable-objects export --worker <worker> --class <class> (--name <name> [--jurisdiction <j>] | --id <id>) [--bookmark <b> | --timestamp <t>] [--output <file>]`; default output `<name or id>.sqlite`; `--dry-run` supported | Cloudflare API tooling reference |

The export documentation PR on `cloudflare-docs` (#36111) is **still an open Draft** (commits through 2026-12-15) and its changelog post and guide URLs return 404 on the public docs site, so the export REST API is treated as **beta** (see `doc/data-portability.md` §B3).

## Export capability evaluation (CLI 1.0, 2026-12-08)

| Aspect | Finding |
|---|---|
| Scope | **Per object.** One call exports one Durable Object selected by id or name. No whole-namespace export is documented; migrating everything means looping over the names you tracked. |
| Freshness | Default export is the newest state in **durable (cold) storage**, which **can lag recent writes**; the object is not woken. Pin with `bookmark`/`timestamp` (≤30 days). |
| Completeness | `BOOKMARK.txt` on a complete export; **`INCOMPLETE.txt`** when history could not be fully read — not authoritative. |
| Failure modes | `409` bookmark not yet durable; `503` too many concurrent exports. |
| Status | New with CLI 1.0; docs still Draft; endpoint in a versioned API schema. Treat as **beta**; verify flags with `--dry-run` at deployment. |
| Permissions | Workers Metadata Read-Only, Workers Editor, Workers Content Read-Only, Workers Admin, Workers Scripts Write/Read. |
| Live test | **Deferred and unverified** — needs a deployed Worker and object. |

## What this spike built and actually ran locally

| Piece | Location | Exercised here? |
|---|---|---|
| Storage port + SQLite adapter (reference, default) | `src/pawdividend/storage.py` (`SqliteTransactionAdapter`) | Yes — full suite |
| Durable Object SQL adapter | `src/pawdividend/storage.py` (`DurableObjectSqlAdapter`) | Yes via emulator |
| Durable Object SQL **emulator** (exposes only `exec(...) -> to_array()/one()`) | `src/pawdividend/storage.py` (`DurableObjectSqlEmulator`) | Yes |
| Seeding through SQL statements instead of copying a database file | `app.create_app(storage_backend="cloudflare_do_emulator")`; `scripts/39_export_worker_seed.py` | Yes |
| Export → restore → verify (counts, currency balances, reconciliation) | `src/pawdividend/portability.py`, `scripts/38_export_restore_roundtrip.py`, `artifacts/public/phase2e_portability_roundtrip.json` | Yes |
| Worker entry, DO class, `wrangler.jsonc`, `pyproject.toml` | `deploy/cloudflare/` | **No — written only** |
| `pywrangler dev`, real DO SQL, `cf durable-objects export` | — | **No — deferred** |

What the adapter layer changes for Cloudflare (all inside `storage.py` / `app.py`, no business-rule edits):

- `BEGIN IMMEDIATE` / commit / rollback statements in `ledger.py` are recognised by the adapter and mapped to the Durable Object transaction hooks instead of being sent as SQL.
- Rows come back as dict-like objects that also support positional access and value iteration, matching `sqlite3.Row` use in receipts and reconciliation.
- Provider exceptions are translated to `StorageError(integrity=True|False)`; the quota handler in `app.py` accepts both the SQLite exception and the neutral flag.
- `with lock, conn:` keeps working; `make_lock()` falls back to a no-op lock where threads do not exist (a Durable Object serialises requests per object).

## Verified locally (this repository, 2026-12-17)

- Regression suite, default backend: **108 passed**.
- Regression suite through the Durable Object adapter (`PAWDIVIDEND_STORAGE_BACKEND=cloudflare_do_emulator`): **108 passed** — see `artifacts/public/phase2e_adapter_suite_evidence.json`.
- Phase 2B-R adversarial harness through the adapter: **63 / 63**; independent browser harness: **17 / 17**.
- Roundtrip: DO-emulated workspace exported and restored into standalone SQLite; 10 table counts, 2 currencies (MYR/USD) and all reconciliation invariants matched (`artifacts/public/phase2e_portability_roundtrip.json`).

## Concrete compatibility findings

| # | Finding | Status / mitigation |
|---|---|---|
| C1 | `pawdividend.privacy` imports `cryptography` (Rust extension). Cloudflare's supported-package list names FastAPI, Pydantic and others, not `cryptography`; an import failure would stop the Worker app from starting. | **Open blocker.** Options: (a) implement a Web Crypto (`crypto.subtle`) Fernet-compatible cipher through the JS FFI; (b) keep contact metadata encryption on a small external service; (c) Container fallback. Do **not** disable encryption. |
| C2 | `/` renders `index.html` from disk and `/static/*` is mounted with FastAPI `StaticFiles`; the Worker has no filesystem. | **Open.** Workers Static Assets with `run_worker_first: true` can serve assets, but `render_index_html` (analytics injection, nonce) must read from the `ASSETS` binding or bundled text module. |
| C3 | `intelligence.py` imports `numpy` and `PIL`; both exist in Pyodide, but cold-start cost and the pinned versions are untested on Workers. | **Unverified.** Measure on first deploy; the rules fallback path tolerates missing photo features. |
| C4 | One process holds up to 24 workspaces; Cloudflare maps session token → `WORKSPACE.getByName(token)` (one Durable Object each). The in-process admission counters in `sandbox.py` (per-client session cap, creations/min) have no direct equivalent. | **Design item.** Use a small admission Durable Object (or KV counters) keyed by client IP; per-object serialisation replaces the workspace lock. |
| C5 | Local seeding copies a SQLite file; Workers have none. | **Addressed in spike**: seed is SQL statements applied through the adapter on first use (`deploy/cloudflare/seed_data.py`). |
| C6 | Ledger wraps work in `with lock, conn:` and calls `BEGIN IMMEDIATE`; Durable Object SQL commits each `exec` atomically and offers `transactionSync` for multi-statement atomicity. | **Adapted locally; live semantics unverified.** Real DO wants the write block wrapped in `transactionSync`; the emulator keeps SQLite transactions, so atomicity across multi-statement blocks on real DO must be re-tested before money rules can be trusted there. |
| C7 | `PRAGMA journal_mode=WAL`, `synchronous`, `foreign_keys=ON` are applied in `connect_db`. | **Unverified on DO SQL**; foreign-key defaults and allowed PRAGMAs must be checked on a real object. The emulator enables foreign keys explicitly. |

### Why not D1 or Containers now

- **D1** is one database per binding with `batch()` transactions, not per-workspace databases with interactive transactions. PawDividend's isolation model is one SQLite database per workspace and its ledger uses `BEGIN IMMEDIATE`; mapping that onto D1 would mean rewriting the transaction layer and sharing tables across simulated sessions. Export would be whole-database, not per workspace. Revisit only if Durable Object SQLite proves unusable.
- **Cloudflare Containers** would run the existing `Dockerfile` unchanged — the clean escape hatch if C1/C2 cannot be solved inside Workers, at the cost of always-on container pricing. Holds no advantage while the Workers blockers look tractable. Neither was provisioned or benchmarked.

## Unverified — deferred to the authorised deployment phase

1. `uv run pywrangler dev` boot of `deploy/cloudflare/worker.py` on a real Python Worker runtime.
2. Actual `ctx.storage.sql` behaviour: PRAGMAs, foreign keys, trigger DDL, error messages (`JsException`), `transactionSync` wrapping.
3. `cf durable-objects export` / REST export against a real object, including `BOOKMARK.txt`, `INCOMPLETE.txt`, `409`/`503` handling and cold-storage lag.
4. Account-level export limits and `cf` 1.0 flag stability.
5. Cold-start latency and CPU for `numpy`/`PIL` imports inside a Worker.

## Cost note (not a commitment)

Workers paid plan is US$5/month; Durable Objects SQLite billing covers requests, row reads/writes and storage. For the judge-sized demo (about five concurrent workspaces, short sessions) the expected charge is at or near the plan minimum — **an estimate, not a quote**, and no plan was changed.
