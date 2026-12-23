# Workspace data portability and migration

PawDividend workspaces are **disposable simulated sandboxes**, but the data must never be trapped in one provider. This document defines how a workspace leaves Cloudflare and arrives in the standalone FastAPI + SQLite deployment with its meaning intact. Both export forms are now verified: the portable SQL bundle locally and the cloud object export against the deployed Worker (Phase 3, `artifacts/public/phase3_cloud_export_restore.json`).

Referenced from `doc/adr-0002-hosting-and-runtime-architecture.md` and `doc/deployment.md`.

## What is portable

A workspace is one SQLite database: the tables in `src/pawdividend/db.py` plus the derived facts that matter — per-table record counts, per-currency ledger bucket balances, and ledger reconciliation. Two formats carry it:

| Format | Produced by | Used when |
|---|---|---|
| **Portable SQL bundle** (statements + fingerprint) | `pawdividend.portability.export_workspace(adapter)`; demonstrated by `scripts/38_export_restore_roundtrip.py` | Local verification, moving a workspace out of any storage adapter, tests |
| **Cloudflare object export** (`.zip` with `main.sqlite`, `main.sqlite-wal`) | `cf durable-objects export` or `GET /accounts/{account_id}/workers/durable_objects/namespaces/{id}/export` | Leaving the Cloudflare deployment — **verified Phase 3 (20/20 checks)**; content-based freshness check required |

## A. Move a workspace from the standalone deployment (SQL bundle)

1. Export: run `scripts/38_export_restore_roundtrip.py` as a template, or call `export_workspace(adapter)` where `adapter` is `SqliteTransactionAdapter.open(path)`. The bundle is `{schema: "pawdividend.workspace_portability.v1", statements: [...], fingerprint: {...}}` — plain SQL statements in restore-safe order (tables → rows → indexes → triggers) plus the fingerprint.
2. Restore into a fresh database: `restore_workspace(bundle, target_path)`. It creates the schema and rows, re-computes the fingerprint and returns `{"verification": {"passed": true, ...}}`.
3. Verify independently: open the restored file with the standalone app (`python scripts/run_pawdividend_app.py` after placing it, or `_workspace_app` as in the script) and check `GET /api/operator/reconcile` returns `reconciled_exact: true`.

## Phase 3 — verified against the deployed Worker (2026-12-17)

The Cloudflare export path below is **no longer unverified**. It was executed against `pawdividend.elasticbanana.com`; evidence in `artifacts/public/phase3_cloud_export_restore.json` (**20/20 checks**, content-based freshness verification from the Phase 3 closeout).

Measured facts that differ from a naive reading of the docs:

- **Export reads durable (cold) storage.** Immediately after a write the archive contains an *empty* `main.sqlite` (4,096 B) and an empty `main.sqlite-wal` (32 B) — the latest writes are not yet in the exported snapshot. Once the Durable Object goes idle and its state is flushed, the same request returns a populated database. In our run the populated archive appeared after **65.4 s of idle time** (8 attempts at 8 s intervals); a separate earlier observation showed the same after ~100 s. Calling `ctx.storage.sync()` at the end of each Worker request did not shorten this lag in our test.
- **Verify freshness by content, never by file size (improved procedure, Phase 3 closeout).** File sizes are not a trustworthy signal — an empty archive and a complete archive can look alike, and a half-flushed WAL is worse than an obviously empty one. Poll the export until *all* of these hold on the extracted database:
  1. **Expected transaction identifiers exist.** The gift you made before exporting is present with its exact id and idempotency key:
     `SELECT id, idempotency_key FROM contributions WHERE id = ?` (and it matches), plus the receipt for that contribution (`SELECT COUNT(*) FROM receipts WHERE contribution_id = ?` ≥ 1).
  2. **Expected ledger postings exist.** Compare the exported rows for that contribution (`SELECT bucket, entry_type, amount_cents, direction FROM ledger_entries WHERE contribution_id = ?`) with the live ledger (`GET /api/operator/export/json`, same `contribution_id`): the sorted posting sets must be identical — proving the whole transaction landed, not part of it.
  3. **Balances match the live reconciliation.** `pawdividend.portability.workspace_fingerprint(exported_db)["ledger_bucket_net_cents"]` must equal the per-currency buckets returned by the live `GET /api/operator/reconcile`.
  4. **Reconciliation still passes.** `workspace_fingerprint(...)["reconciliation"]["reconciled_exact"]` must be `true`.
  `scripts/42_cloud_export_restore.py` implements exactly this predicate in `exported_freshness()` and records each polling attempt's identifier/balance/reconciliation checks (`freshness_observations` in its evidence file). A restore that passes these four conditions is safe to accept; one that fails any of them is stale or partial — poll again or re-export by bookmark.
- **Selecting the object:** `durable_object_name=<session token>` **plus `jurisdiction=none`**; omitting `jurisdiction` returned HTTP 400 for us. `cf durable-objects export --worker pawdividend --class WorkspaceDurableObject --name <token>` (CLI 1.0) works when `CLOUDFLARE_API_TOKEN` is set (it does not reuse the wrangler OAuth login) and prints `{"file": …, "incomplete": false}`.
- **Archive layout confirmed:** `main.sqlite`, `main.sqlite-wal`, `BOOKMARK.txt`; no `INCOMPLETE.txt` on complete exports. `PRAGMA integrity_check` = ok; 10 workspace tables present; `sqlite_sequence` internal table also present.
- **Restore result:** restored into a fresh standalone SQLite database; 10 table counts, MYR/USD ledger bucket balances and reconciliation matched exactly and equalled the live HTTP `/api/operator/reconcile` response.

## B. Export a Durable Object database (Cloudflare → standalone)

> **Status (verified Phase 3; re-checked 2026-12-23):** executed against the deployed Worker `pawdividend.elasticbanana.com` at frozen revision `06cb9ab6`. Running it again needs `CLOUDFLARE_API_TOKEN` and a live workspace token; it is not required for the competition submission because workspaces are disposable. Record the outcome of any future run in `artifacts/public/phase3_cloud_export_restore.json` or a new evidence file.

### B1. Pick the object

Cloudflare exports **one Durable Object at a time**. There is no documented whole-namespace export, so a full migration loops over the objects you want to keep. In this design each browser workspace is one Durable Object named by its session token (the `pawdividend_session` cookie value), created with `getByName(token)`. Record the tokens (or add a manifest object) if you intend to export later; expired workspaces disappear after the 30-minute TTL.

### B2. Export

Cloudflare CLI 1.0 (`cf`, released 2026-12-08) or the REST API:

```bash
# CLI 1.0 — dry-run first, always
cf durable-objects export \
  --worker pawdividend --class WorkspaceDurableObject --name <session-token> \
  --output ws-<session-token>.sqlite --dry-run
cf durable-objects export \
  --worker pawdividend --class WorkspaceDurableObject --name <session-token> \
  --output ws-<session-token>.sqlite

# Equivalent REST call (returns application/zip)
curl -sS -o ws.zip \
  "https://api.cloudflare.com/client/v4/accounts/$CLOUDFLARE_ACCOUNT_ID/workers/durable_objects/namespaces/<namespace-id>/export?durable_object_name=<session-token>" \
  -H "Authorization: Bearer $CLOUDFLARE_API_TOKEN"
```

Options: `--id <64-hex>` instead of `--name`; `--namespace-id` if the worker/class is ambiguous; `--jurisdiction eu|fedramp|us|none`; `--bookmark <bookmark>` or `--timestamp <rfc3339>` for a past state. Token permissions accepted by the REST call: Workers Metadata Read-Only, Workers Editor, Workers Content Read-Only, Workers Admin, Workers Scripts Write/Read. Use the existing Elastic Banana account conventions (`CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`); never commit them.

### B3. Read the export honestly

| Artefact | Meaning |
|---|---|
| `main.sqlite`, `main.sqlite-wal` | The object's database and write-ahead log |
| `BOOKMARK.txt` | The point-in-time bookmark of the exported state — keep it |
| **`INCOMPLETE.txt` present** | Cloudflare could not read all of the object's history; the export is the last readable state. **Do not treat it as authoritative** — record it, do not migrate silently |

**Freshness.** By default the export is the latest state in **durable (cold) storage**, which **can lag recent writes**; exporting does not wake the object. To pin a specific state use a bookmark from `ctx.storage.getCurrentBookmark()` / `getBookmarkForTime()` or a timestamp, both valid for at most 30 days. `409` means the bookmark is not yet durable (or predates an incomplete recovery) — retry later; `503` means too many exports are in progress — retry later.

**Beta status.** The export endpoint and `cf durable-objects export` shipped with Cloudflare CLI 1.0 on 2026-12-08 and are new. Cloudflare's public documentation for them is still an **open draft** (cloudflare-docs PR #36111, still Draft with commits through 2026-12-15; the changelog post and guide URLs currently 404), and the endpoint appears in a versioned API schema. Treat the REST API as **beta**: expect change, do not build automation that assumes stability, and re-verify flags at deployment. Account-level export limits exist per that documentation work but the numbers are **not verified** here.

### B4. Restore into the standalone SQLite deployment

1. Unzip. If `INCOMPLETE.txt` is present, stop and record why.
2. Fold the WAL into the main file and check integrity:
   ```bash
   sqlite3 main.sqlite "PRAGMA journal_mode; PRAGMA wal_checkpoint(TRUNCATE); PRAGMA integrity_check;"
   ```
   Expect `wal` (or `delete` after checkpoint) and `ok`. Keep `main.sqlite-wal` beside `main.sqlite` until the checkpoint succeeds.
3. Verify the workspace still means the same thing, using the same fingerprint as the SQL bundle:
   ```bash
   PYTHONPATH=src .venv/bin/python - <<'PY'
   from pawdividend.storage import SqliteTransactionAdapter
   from pawdividend.portability import workspace_fingerprint
   a = SqliteTransactionAdapter.open("main.sqlite")
   print(workspace_fingerprint(a))
   PY
   ```
   Compare with the pre-export fingerprint you recorded (table counts, per-currency ledger bucket balances, `reconciled_exact: true`). The reconciliation is recomputed from the ledger, so a mismatch means the export is stale or incomplete — re-export by bookmark or investigate before migrating.
4. If the result must be a fresh standalone file (for example to normalise schema), convert: `.dump` through `sqlite3 main.sqlite .dump`, or run `restore_workspace` after exporting a bundle from the opened adapter.
5. Announce the restored workspace in the standalone deployment as usual; no code change is needed because the schema and SQL dialect are shared.

## C. What has been demonstrated locally

`scripts/38_export_restore_roundtrip.py` runs a synthetic workspace on the **Durable Object storage adapter** (emulated DO SQL surface), performs a contribution with a sponsor match, an animal intake with the advisory comparator, an early campaign close with reversion grants, exports through the storage port, restores into a **fresh standalone SQLite database**, and compares fingerprints. It also re-runs `/api/operator/reconcile` over HTTP against the restored database. Results are written to `artifacts/public/phase2e_portability_roundtrip.json`. Tests: `tests/test_phase2e_storage_port.py`.

## D. Explicitly out of scope

No multi-cloud orchestration, no scheduled backup service, no point-in-time retention policy, no cross-region replication. A workspace that matters can be exported; everything else is a sandbox that expires.

## E. Resolved items and residual scope

| Item | Status |
|---|---|
| Running `cf durable-objects export` against a real object | **Verified Phase 3** (REST + CLI, see above). Local equivalent verified in Phase 2F: the workerd Durable Object SQLite file from `pywrangler dev` was located, `PRAGMA integrity_check` = ok, exported through the storage port and restored into a fresh standalone database — record counts, MYR/USD balances and reconciliation matched (`artifacts/public/phase2f_workers_runtime_validation.json`) |
| `BOOKMARK.txt` / `INCOMPLETE.txt` handling on a real export | **Verified Phase 3** — bookmark present, no `INCOMPLETE.txt` on complete export; `INCOMPLETE.txt` path itself not triggered, so treat its presence as non-authoritative if ever seen |
| Cold-storage lag between a write and an export | **Measured Phase 3** — populated archive after ~63–65 s idle (empty before); freshness verified by content on extracted database, not file size |
| Account-level export limits and beta flag stability | Not published in retrievable docs; API is beta — use `--dry-run` and re-verify flags before any future export automation |
| `PRAGMA foreign_keys` / trigger DDL on DO SQLite | Exercised through the deployed Worker validation and the real object export/restore; not separately isolated as a standalone test |
