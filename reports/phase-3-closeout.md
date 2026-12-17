# Phase 3 closeout — atomic financial transactions, export verification, revision clarity, toolkit

**Date:** 2026-12-17. **Live URL:** https://pawdividend.elasticbanana.com/ (simulation only; live fundraising, real payments and official tax receipts remain disabled). Repository **private**. Stopped at the competition submission preparation gate — no Kaggle submission.

## 1. Atomic multi-statement financial transactions (Durable Object `transactionSync`)

| Piece | Change |
|---|---|
| `src/pawdividend/storage.py` — `DurableObjectSqlAdapter.run_atomic(operation)` | Runs a synchronous callable as one all-or-nothing transaction. On real Durable Objects it calls `ctx.storage.transactionSync` with a Pyodide `create_proxy` callback that stores the Python result/exception; a raised Python exception reaches JS, `transactionSync` rolls every write back, and the original Python error is re-raised. Emulator path uses begin/commit/rollback hooks with the same semantics. Provider errors become `StorageError(integrity=…)`. |
| `deploy/cloudflare/worker.py` | Every synchronous FastAPI endpoint runs inside one `ctx.storage.transactionSync` transaction: the inline threadpool shim (`_run_inline`, which replaced `anyio.to_thread` because Workers have no threads) wraps `func(*args, **kwargs)` in the active `adapter.run_atomic`. The active runner is stored in a **`contextvars.ContextVar`** — a module global was wrong: several Durable Objects share one Python isolate and a global leaked the wrong object ("Cannot perform I/O on behalf of a different Durable Object" under 5 concurrent users). Seeding is also atomic (`adapter.run_atomic(executescript(SEED_SQL))`). |
| Standalone SQLite preserved | `SqliteTransactionAdapter` unchanged; ledger/charity blocks still use `BEGIN IMMEDIATE` + commit/rollback. `run_atomic` simply delegates for SQLite. Business rules, ledger logic, API and schema untouched. |

Concurrency detail worth stating plainly: because endpoints are fully synchronous, the JS transaction callback completes within the same synchronous Python call — no `await` occurs inside `transactionSync`. Concurrent users on different Durable Objects are isolated by the per-task context variable.

## 2. Fault-injection tests (`tests/test_phase3_closeout.py`, 12 tests)

A delegating `FaultyAdapter` raises `RuntimeError("injected storage fault")` on the N-th write statement. For **both** the SQLite adapter and the Durable Object adapter (emulator), the test sweeps N = 1, 2, … until the operation succeeds and at every failing point asserts:

- the request returns HTTP 500 and the whole workspace fingerprint is **identical to before** — record counts per table, per-currency ledger bucket balances, reconciliation flags and counts;
- no partial postings, no balance change, no duplicate rows;
- the successful attempt after the last fault point leaves reconciliation `reconciled_exact: true`.

Operations covered: **interrupted donations** (≥5 fault points), **sponsor matching pool creation** (≥3), **refunds** and **reversals** (each ≥1, fresh settled contribution created first), **campaign settlement** with reversion grants (≥3). Plus direct tests that `run_atomic` uses the transaction runner and rolls back, and that a provider error is surfaced as `StorageError(integrity=True)`.

Full repository suite: **129 passed** (117 prior + 12 new).

## 3. Verification on the real runtime and deployment

| Step | Result |
|---|---|
| Local Workers runtime (`pywrangler dev` / workerd, real SQLite-backed Durable Objects) after the transaction change | **30 / 30** checks passed (`scripts/40_workers_runtime_validation.py`), including 5 concurrent users on separate Durable Objects |
| Deploy | `npx wrangler@4.175.0 deploy` from `deploy/cloudflare` (`.venv`/`.venv-workers` removed for the 63.9 MiB limit) → version **`f4261f40-2eb8-4562-b798-758c7c2ea29f`**, commit **`82ba28270340a08d997b19e5acac8f1d98f906bc`** |
| Live validation against the corrected revision | **25 / 25** (`artifacts/public/phase3_live_validation.json`) — four personas, accounting, live-payment refusal, tax-toggle refusal, reconciliation PASS, exports, second-browser isolation, 5 concurrent users; timings: first cold workspace 3.6 s, second 4.3 s, 5 concurrent 6.1 s |
| `/version.json` / `/api/health` | live `/version.json` reports `82ba282…` (edge cache: request with `Cache-Control: no-cache` or a cache-buster query during verification); `/api/health` → `live_fundraising_enabled: false`, `mode: sandbox_simulated_only`; cookie `Secure; HttpOnly; SameSite=Lax`; HSTS present |
| **Real cloud export → standalone restore with content-based freshness** (`scripts/42_cloud_export_restore.py`) | **20 / 20** (`artifacts/public/phase3_cloud_export_restore.json`): 8 polls over 63.2 s idle; attempt 1 `fresh: false (schema not yet present)`; attempt 8 `fresh: true` — expected contribution id + idempotency key present, 1 receipt, ledger postings identical to live export, MYR/USD balances equal live HTTP reconcile, `reconciled_exact: true`; restored into fresh standalone SQLite: 10 table counts, balances, reconciliation all preserved; archive `main.sqlite` + `main.sqlite-wal` + `BOOKMARK.txt`, no `INCOMPLETE.txt` |

## 4. Export verification procedure improved (`doc/data-portability.md`, `scripts/42`)

The procedure no longer relies on WAL/file size. Freshness is proven on the extracted database by four content checks, polled until all hold:

1. expected transaction **identifiers** exist — contribution id with its idempotency key, and the receipt for that contribution;
2. expected **ledger postings** for that contribution are identical to the live ledger export (`GET /api/operator/export/json`): sorted `(bucket, entry_type, amount_cents, direction)` sets;
3. **balances** match the live `GET /api/operator/reconcile` per-currency buckets (`workspace_fingerprint`);
4. **reconciliation** still reports `reconciled_exact: true`.

Evidence records every poll's check outcome. Measured lag remains ~63–65 s of Durable Object idle time before the export reflects the writes.

## 5. Repository vs deployment revision discrepancy — resolved explicitly

The prior report left `/version.json` = `2fb78dc` while repository HEAD had advanced through documentation commits; that ambiguity is now explicit and automated.

- **Deployed code revision:** `82ba28270340a08d997b19e5acac8f1d98f906bc` (Worker version `f4261f40-…`), built into `dist/version.json` at deploy time.
- **`scripts/44_verify_deployed_revision.py`** fetches live `/version.json`, checks the deployed commit exists and is an ancestor of HEAD, asserts **no runtime-allowlist file changed** between the deployed commit and HEAD or the working tree, and lists every commit after the deploy as documentation/evidence-only. Output: `artifacts/public/phase3_revision_state.json`.
- All commits after `82ba282` are documentation and evidence commits (this report, validation/export artifacts, revision state). `doc/cloudflare-release-runbook.md` and `deploy/cloudflare/README.md` state that `/version.json` names the deployed *code* commit, which may be older than HEAD by docs commits, and how to verify with `scripts/44`.

## 6. Adoption Toolkit completed (`doc/adoption-toolkit/`)

Added, linked from the toolkit README, and included in the rebuilt printable HTML/PDF (`scripts/34_build_adoption_toolkit_printable.py`):

- `06-one-page-marketing-guide.md` — one-page message, audiences, messages that work / do not, a seven-day launch, how you would know it is working;
- `07-sponsor-outreach-suggestions.md` — who to approach first, the small specific ask, message templates, objection answers, what not to do;
- `08-operator-implementation-guide.md` — roles, seven-step implementation, 15-minute daily routine, settings that matter, records to keep, escalation triggers.

All advisory, CC BY 4.0, "not legal, tax, accounting or regulatory advice", "not validated", simulation-first. Printable: 39,430-byte HTML + 212,208-byte PDF. Existing documents unchanged in purpose.

## 7. Guardrails held

- Repository `hmarquardt/pawdividend` remains **private** (public release awaits explicit approval).
- Live fundraising, real payment and official tax-receipt locks unchanged; `/api/health` verified `live_fundraising_enabled: false`; live payment outcome rejected 422 and tax-toggle 400 in the live validation.
- No new infrastructure, no new accounts, no scope expansion, no broad audit. Stopped at the **competition submission preparation gate**; no Kaggle action.
