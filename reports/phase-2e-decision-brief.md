# Phase 2E decision brief — Cloudflare hosting spike

**Nothing deployed, nothing spent, no TypeScript rewrite.** The standalone FastAPI + SQLite deployment is unchanged and remains the default.

## 1. Supersession and new recommendation

`doc/hosting-recommendation.md` now marks the **Fly.io** recommendation **SUPERSEDED**. Preferred host for `pawdividend.elasticbanana.com`: **Cloudflare Python Workers + FastAPI ASGI + one SQLite-backed Durable Object per browser workspace**, on the existing Elastic Banana Cloudflare account and `elasticbanana.com` zone (`deploy/cloudflare/`, Worker name `pawdividend`). Fallback: Cloudflare Containers running the existing `Dockerfile`; Fly.io kept only as a documented fallback. D1 evaluated and not chosen. ADR-0002 carries the addendum.

## 2. What was verified from Cloudflare documentation

FastAPI is supported in Python Workers via `workers.asgi.entrypoint`; SQLite Durable Objects are GA and writable in Python; Cloudflare CLI `cf` 1.0 (Dec 8, 2026) adds `cf durable-objects export` and REST `GET /accounts/{account_id}/workers/durable_objects/namespaces/{id}/export`. **Export limits:** per object only (no whole-namespace export); default state is cold storage that can lag recent writes; `BOOKMARK.txt` on complete exports, `INCOMPLETE.txt` otherwise; bookmark/timestamp ≤30 days; 409/503 retry. **Status: beta** — the export docs PR is still an open draft and its changelog/guide URLs 404. Details: `doc/cloudflare-compatibility-spike.md`.

## 3. What was built and actually tested locally

- Storage port isolated in `src/pawdividend/storage.py`: `SqliteTransactionAdapter` (default, unchanged behaviour) and `DurableObjectSqlAdapter` over an emulator that exposes only the DO SQL surface (`exec → to_array()`). Business logic untouched.
- **110 tests pass on the standalone backend and 110 pass through the Durable Object adapter** (no skips). Adversarial harness **63/63** and browser harness **17/17** both pass through the adapter.
- **Export → restore roundtrip** (`scripts/38_export_restore_roundtrip.py`): DO-emulated workspace (contribution + match, animal intake with advisory comparator, early close with reversion grants) exported through the port, restored into a fresh standalone SQLite database: **10 tables, 2 currencies (MYR/USD), 0 mismatches, reconciliation `reconciled_exact: true` before and after**. Evidence: `artifacts/public/phase2e_portability_roundtrip.json`, `phase2e_adapter_suite_evidence.json`.
- Migration procedure written in **`doc/data-portability.md`** and referenced from `doc/adr-0002-hosting-and-runtime-architecture.md`, `doc/deployment.md` and the Adoption Toolkit quickstart.

## 4. Concrete blockers before any Cloudflare deployment (unverified items)

| Blocker | Mitigation path |
|---|---|
| `cryptography` (Rust) imported by `pawdividend.privacy`; not on Cloudflare's supported-package list | Web Crypto cipher via JS FFI, or Container fallback; encryption must not be disabled |
| `index.html` rendered from disk; `/static` via FastAPI `StaticFiles` | Serve via Workers Static Assets / bundled text module |
| In-process admission counters (3 sessions/client, 6 creations/min) | Small admission DO or KV keyed by client |
| Ledger `with lock, conn:` + `BEGIN IMMEDIATE` vs DO `transactionSync` | Wrap writes in `transactionSync` in the Worker entry; re-test multi-statement atomicity on a real object |

**Deferred to the authorised deployment phase (labelled unverified):** `pywrangler dev` boot on Workers, real DO SQL pragma/foreign-key/trigger/error behaviour, live `cf durable-objects export` (BOOKMARK/INCOMPLETE handling, 409/503), cold-storage lag, account export limits, cold-start cost.

## 5. Owner actions

1. Review and accept the Cloudflare supersession (or decline and keep the standalone/Fly fallback).
2. Decide whether to fund the blockers C1–C4 (Workers path) or take the Containers fallback.
3. Everything from Phase 2D remains open: seven provenance confirmations, official Kaggle pages, hosting spend approval, Pixel 9a acceptance, notebook/video/write-up.

Full detail: `reports/phase-2e-findings.md`.
