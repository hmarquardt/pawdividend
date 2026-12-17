# PawDividend Phase 2E findings — Cloudflare compatibility spike and data portability

**December 17, 2026 · bounded spike (not an audit).** Scope: supersede the Fly.io hosting recommendation, test Cloudflare Python Workers + FastAPI ASGI + SQLite-backed Durable Objects against the existing application, isolate provider storage behind a port, prove export/restore into the standalone SQLite deployment, and document migration. **Nothing deployed, no paid resource created, no TypeScript rewrite; the standalone FastAPI/SQLite path is unchanged and remains the default.**

## 1. Results at a glance

| Check | Result |
|---|---|
| Test suite, default (standalone SQLite) backend | **110 passed** in 54.13 s |
| Test suite, Durable Object adapter (`PAWDIVIDEND_STORAGE_BACKEND=cloudflare_do_emulator`) | **110 passed** (no test skipped) |
| Phase 2B-R adversarial harness, default / DO adapter | **63 / 63** both ways |
| Independent browser harness, DO adapter | **17 / 17** |
| Release verifier | **passed** — 51 runtime files hash-verified, 0 leaks |
| Export → restore roundtrip (`scripts/38_export_restore_roundtrip.py`) | **passed** — 10 tables, 2 currencies, 0 mismatches, reconciliation `reconciled_exact: true` before and after |
| New tests (`tests/test_phase2e_storage_port.py`) | 9 tests (adapter, portability, docs) |

Evidence: `artifacts/public/phase2e_portability_roundtrip.json`, `phase2e_adapter_suite_evidence.json`, `phase2e_do_adapter_api_evidence.json`, `phase2e_do_adapter_browser_evidence.json`.

## 2. What changed in the application (isolation, not rewrite)

- **New `src/pawdividend/storage.py`** — the provider port (`execute`, `executemany`, `executescript`, `cursor`, `commit`, `rollback`, `close`, context manager) with `SqliteTransactionAdapter` (reference/default), `DurableObjectSqlAdapter` (Cloudflare spike, normalises `BEGIN IMMEDIATE`/commit/rollback, dict-rows with sqlite3.Row behaviour, `StorageError(integrity=…)` translation) and `DurableObjectSqlEmulator` (narrow DO SQL surface for local tests). `make_lock()` keeps `threading.RLock` locally and degrades to a no-op where threads do not exist.
- **`app.py`** — `create_app(..., storage_backend=)` resolves `PAWDIVIDEND_STORAGE_BACKEND` (default `sqlite`); `_workspace_app` opens the adapter and, in DO mode, seeds from portable SQL statements instead of copying a database file. Business rules, ledger postings, eligibility, receipts and the frontend are untouched.
- **New `src/pawdividend/portability.py`** — `export_workspace` / `restore_workspace` / `workspace_fingerprint` / `compare_fingerprints`; deterministic restore-safe SQL dump (`portable_dump_statements`).
- **`scripts/38_export_restore_roundtrip.py`**, **`scripts/39_export_worker_seed.py`** (generates `deploy/cloudflare/seed_data.py`), **`deploy/cloudflare/{worker.py,wrangler.jsonc,pyproject.toml,README.md}`** (spike skeleton, not executed on Cloudflare).
- **`scripts/24_phase2br_independent_review.py`** — the one place where the reviewer harness caught a provider exception type now accepts the adapter's neutral `StorageError(integrity=True)` alongside `sqlite3.IntegrityError`; no check changed and 63/63 holds on both backends.
- **`scripts/30_build_release_artifact.py`** — `storage` and `portability` added to the runtime allowlist (51 files).

## 3. Cloudflare capability evaluation (documented in `doc/cloudflare-compatibility-spike.md`)

- **Verified from Cloudflare docs (2026-12-17):** FastAPI is supported in Python Workers through the Workers ASGI server (`workers.asgi.entrypoint`); SQLite-backed Durable Objects are GA and writable in Python (`ctx.storage.sql.exec`, `new_sqlite_classes`); Cloudflare CLI `cf` 1.0 went GA on **2026-12-08** and adds `cf durable-objects export` (downloads one object's database as SQLite without waking it); REST `GET /accounts/{account_id}/workers/durable_objects/namespaces/{id}/export` returns a zip of `main.sqlite` + `main.sqlite-wal` with `BOOKMARK.txt`, or `INCOMPLETE.txt` when history was unreadable; bookmarks/timestamps limited to 30 days; `409`/`503` retry semantics.
- **Limitations recorded:** export is **per object** (no whole-namespace export; a full migration loops over tracked names); default export is **cold-storage state that can lag recent writes**; the documentation PR (#36111) is still a Draft and the changelog/guide URLs 404, so the export REST API is treated as **beta**.
- **Concrete blockers before deployment:** `cryptography` (Rust) import in `pawdividend.privacy`; disk-based `index.html` rendering vs Static Assets; in-process admission counters vs DO mapping; real-DO transaction (`transactionSync`) and PRAGMA behaviour. **D1 not chosen** (per-binding database, no interactive transaction fit, whole-DB export); **Cloudflare Containers** is the contingency (existing `Dockerfile`, no rewrite).
- **Deferred and labelled unverified:** running the Worker (`pywrangler dev`), real DO SQL semantics, live `cf durable-objects export` / REST export, account export limits, cold-start costs.

## 4. Migration procedure (`doc/data-portability.md`)

Export from Cloudflare is per-object via `cf durable-objects export` or the REST endpoint; check `INCOMPLETE.txt`, keep `BOOKMARK.txt`, checkpoint the WAL, run `PRAGMA integrity_check`, then compare `workspace_fingerprint` (record counts, per-currency ledger bucket balances, reconciliation) against the pre-export fingerprint before opening the restored workspace in the standalone deployment. The portable SQL bundle path (`export_workspace`/`restore_workspace`) is demonstrated and tested locally. Referenced from `doc/adr-0002-hosting-and-runtime-architecture.md`, `doc/deployment.md` and the Adoption Toolkit quickstart.

## 5. Supersession

`doc/hosting-recommendation.md` now marks the Fly.io recommendation **SUPERSEDED** (kept as fallback); `doc/adr-0002-hosting-and-runtime-architecture.md` carries the Phase 2E addendum (Cloudflare preferred, standalone Option A preserved, storage port, portability pointer). `fly.toml` remains as fallback; the standalone `Dockerfile` path is unchanged.

## 6. Still unresolved (owner / authorised deployment phase)

1. Cloudflare blockers C1–C4 (cryptography, static rendering, admission counters, DO transaction semantics) addressed and verified on a real Worker.
2. Live export test and cold-storage lag measurement.
3. All previous owner gates (provenance confirmations, official Kaggle pages, hosting spend approval, Pixel 9a acceptance, notebook/video/write-up). Nothing in Phase 2E changes them.
