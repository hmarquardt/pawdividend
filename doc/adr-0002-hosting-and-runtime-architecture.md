# ADR-0002 — Hosting and runtime architecture for the PawDividend sandbox

**Status:** Proposed (Phase 2C, not deployed). Companion to the Phase 1 `architecture-decision-record.md`.

## Phase 2E addendum — preferred host supersession and storage port (2026-12-17)

- **Cloudflare is now the preferred hosted path for `pawdividend.elasticbanana.com`, superseding Fly.io**, pending an authorised deployment phase: a Python Worker running FastAPI through the Workers ASGI adapter with one SQLite-backed Durable Object per browser workspace. Evaluation, verified facts, limitations and open blockers: `doc/cloudflare-compatibility-spike.md`. Fly.io (`fly.toml`) remains as fallback; D1 was rejected for per-workspace isolation and interactive ledger transactions; Cloudflare Containers is the contingency.
- **Option A (standalone FastAPI + SQLite) is preserved unchanged as the reference and the default deployment.** `PAWDIVIDEND_STORAGE_BACKEND=sqlite` needs nothing from Cloudflare.
- **Storage is isolated behind a port.** `src/pawdividend/storage.py` defines transaction adapters (`SqliteTransactionAdapter`, `DurableObjectSqlAdapter`) and `make_lock()`; business logic in `ledger.py`, `receipts.py`, `charity_admin.py`, `app.py` talks only to `execute/executemany/executescript/cursor/commit/rollback/close` and the `with lock, conn:` context. Provider-specific concerns (connection, PRAGMAs, transaction-control statements, error types, locks) stay inside the adapters.
- **Migration and export** follow `doc/data-portability.md`: workspace export/restore with record-count, currency-balance and reconciliation verification (`src/pawdividend/portability.py`, `scripts/38_export_restore_roundtrip.py`), and the per-object Cloudflare export (`cf durable-objects export`, beta; live verification deferred to deployment).

## Context

PawDividend is a FastAPI + SQLite WAL application serving one isolated, disposable *workspace* per browser session (a copied SQLite database per capability, one in-process lock per workspace, body cap, per-workspace rate limits and admission bounds). It must be available through judging, cost almost nothing, be trivially reproducible, and never expose restricted data or weights. Expected public audience: a small number of judges/reviewers — the owner direction anticipates as few as five simultaneous users.

## Options evaluated

| Option | Isolation | Judging availability | Recurring cost | Effort / risk | Verdict |
|---|---|---|---|---|---|
| **A. Keep FastAPI + SQLite WAL on one small container/VPS behind TLS** | Strong: server-issued capability cookie, per-workspace database file, serialized transactions, no cross-workspace identifiers | Good: one long-lived process; a restart drops only disposable workspaces | Low: small container or 1 GB VPS (USD ~5–12/month) plus optional TLS proxy | None. The Phase 2B/2C tests and adversarial checks already apply unchanged | **Chosen** |
| **B. Port serving components to Cloudflare Workers + D1/KV/Durable Objects** | Would need a Durable Object per workspace; D1 does not give per-workspace copied databases | Excellent, but the ledger relies on multi-statement SQLite transactions (`BEGIN IMMEDIATE`) whose D1 semantics differ | Very low (USD ~0–5) | High: rewrite of `ledger.py`, `reconciliation.py`, `sandbox.py`; loses the SQLite CHECK constraints that enforce receipt locks | **Rejected for now** — do not trade verified financial invariants for provider fit |
| **C. Browser-only simulation (client-side ledger)** | Weak: authority moves into the page; no server envelope, no capability cookie, no auditable server ledger | Good on static hosting | Near zero | Medium: reimplement ledger in JS | **Rejected** — invalidates the Phase 2A/2B evidence and the auditability narrative |

## Decision

Adopt **Option A**: one `uvicorn` process, one worker, SQLite WAL workspaces on local disk, behind a TLS reverse proxy on one small host. Set `PAWDIVIDEND_SECURE_COOKIES=1` and `PAWDIVIDEND_TRUST_FORWARDED_FOR=1` only where a trusted proxy terminates TLS. Container memory/CPU limits, proxy-level rate limits and crash cleanup are deployment-gate items.

Re-evaluate Option B only if (a) judging traffic must exceed one process, or (b) the owner standardises on Workers and accepts a documented ledger rewrite with equivalent tests.

## Scaling notes for future adopters (not implemented)

- The workspace registry is in-process: run **one** worker, or externalise sessions (Redis/Postgres) before adding workers.
- Each workspace is a few hundred KB of SQLite; 24 sessions ≈ a few MB. Raise `PAWDIVIDEND_MAX_SESSIONS` and lower the TTL for larger audiences.
- SQLite WAL handles the measured workload (≈3,600 ledger transactions/second in-process) far beyond a judging audience; a real multi-tenant service would move to PostgreSQL with the same posting rules.
- The advisory comparator is pure Python (~0.04 ms/animal) and scales with the process; no GPU or model server is needed.

## Consequences

- **Positive:** every verified invariant remains enforced by the audited code; `requirements-serving.txt` installs in seconds; no external services.
- **Negative:** restart drops open workspaces (disposable, seeded deterministically — the UI reloads); no horizontal scaling; host maintenance required.
- **Preserved:** `LIVE_FUNDRAISING_ENABLED = False`; no real processor; official/tax receipt flags constrained to zero; no restricted data or weights in the deployment tree (`doc/release-allowlist.md`).

## Runtime artifact allowlist and CI gate

See `doc/release-allowlist.md`, `artifacts/public/phase2c_runtime_release_manifest.json` (51 runtime files since Phase 2E, hash-pinned; static preview `dist/` 32 files) and `.github/workflows/ci.yml` (validate on every push/PR; disabled deploy job requiring `workflow_dispatch` + `deploy_production=true` + `PAWDIVIDEND_DEPLOY_ENABLED=true`). No deploy target, token, DNS record or Cloudflare resource exists.
