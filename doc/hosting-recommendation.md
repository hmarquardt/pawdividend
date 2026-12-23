# Hosting recommendation for `pawdividend.elasticbanana.com`

> **Phase 2E update — the Fly.io recommendation below is SUPERSEDED.** The preferred host is now **Cloudflare Python Workers + SQLite-backed Durable Objects**, evaluated in `doc/cloudflare-compatibility-spike.md`, using the existing Elastic Banana Cloudflare account and `elasticbanana.com` zone via `deploy/cloudflare/`. Export/restore and the Cloudflare object-export procedure: `doc/data-portability.md`.
>
> The **standalone FastAPI + SQLite deployment stays the reference and the default** (`requirements-serving.txt`, `Dockerfile`, `PAWDIVIDEND_STORAGE_BACKEND=sqlite`). The Fly.io section below is kept only as a fallback if the Workers blockers cannot be closed.

## Phase 2E — preferred host (Cloudflare), not deployed

- **Shape:** one Python Worker serving FastAPI through the Workers ASGI adapter; each browser workspace is one SQLite-backed Durable Object (session token → `WORKSPACE.getByName(token)`); static files via Workers Static Assets; storage reached only through `DurableObjectSqlAdapter` (`src/pawdividend/storage.py`). No TypeScript rewrite. 
- **Infrastructure reused:** the Elastic Banana Cloudflare account and zone; existing `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` convention; Worker name `pawdividend` does not collide with `elasticbanana` or `elasticbanana-preview`.
- **Cost estimate:** Workers paid plan US$5/month plus Durable Object SQLite usage (requests, row reads/writes, storage). For ~5 concurrent judges the demo should sit at or near the plan minimum. Not a quote; nothing purchased.
- **Validation status (Phase 3/6C, live):** the Worker is deployed at `https://pawdividend.elasticbanana.com/` (frozen code revision `06cb9ab6`, Worker version `46c42184-68da-4a84-a653-13061a4f4e60`). Verified on the real Workers/workerd runtime: contact encryption, Static Assets, inline threadpool shim for sync FastAPI endpoints, bundled advisory/planner artifacts, atomic multi-statement transactions via `ctx.storage.transactionSync`, Durable Object SQLite export→standalone restore with content-based freshness (20/20), live runtime validation 25/25, live API acceptance 43/43 (2026-12-23), production browser acceptance 64/64, and five concurrent isolated users. Earlier Phase 2F 30/30 local checks remain recorded. **Cloudflare Containers** is the fallback; **D1** was evaluated and not chosen. See `doc/cloudflare-compatibility-spike.md`, `doc/cloudflare-release-runbook.md`, `reports/phase-3-closeout.md` and `reports/phase-6c-findings.md`.
- **Data portability:** `doc/data-portability.md` (per-object `cf durable-objects export`, freshness, beta status, restore and verification).

---

## Superseded Phase 2D recommendation (Fly.io fallback)

**Nothing has been deployed. No expense has been incurred.** This recommendation follows `doc/adr-0002-hosting-and-runtime-architecture.md` (Option A: one `uvicorn` process, SQLite workspaces on local disk, TLS terminated by a proxy). It is sized for **about five concurrent judges over a demonstration lifetime of roughly 6–10 weeks**, not for production traffic.

**Fly.io (fallback only since Phase 2E), one `shared-cpu-1x` machine with 512 MB RAM in Singapore (`sin`), built from the repository `Dockerfile` and configured by `fly.toml`.**

Why this one:

- The app already fits one container with a single worker; no database service, cache or object storage is needed. Sandbox workspaces are disposable temp directories that vanish on restart (and expire after 30 minutes anyway), so **no volume, no backup, no migration**.
- Fly terminates TLS at its proxy and issues the certificate for `pawdividend.elasticbanana.com` automatically once the DNS records exist; the app already has `PAWDIVIDEND_SECURE_COOKIES=1` and `PAWDIVIDEND_TRUST_FORWARDED_FOR=1` support that this requires.
- One command to deploy (`fly deploy`) and one command to stop all billing (`fly apps destroy pawdividend`).
- Singapore keeps latency low for Malaysian and regional judges.

### Estimated cost (USD, list prices at the time of writing — confirm in the Fly dashboard before confirming)

| Item | Monthly |
|---|---|
| `shared-cpu-1x`, 512 MB, always on (auto-stop off so judge sessions are not interrupted) | ≈ $3.20 |
| Shared IPv6 + Fly-provided shared IPv4 for the custom-domain redirect | $0 (dedicated IPv4, if wanted, ≈ $2.00) |
| TLS certificate for `pawdividend.elasticbanana.com` | $0 |
| **Estimated total** | **≈ US$3–5 per month**, ≈ US$8–13 for a 10-week demo window |

If the owner prefers a hard cap, a 256 MB machine (≈ $1.95/month) is enough for ~5 judges — the live app measured well under 150 MB RSS locally — but 512 MB leaves headroom for the seal/serialise step. `PAWDIVIDEND_MAX_SESSIONS` can stay at the default 24.

### Alternatives considered

| Option | Monthly | Simplest? | Why not chosen |
|---|---|---|---|
| Hetzner CX22 + Caddy | ≈ €4.30 (~$5) | Less simple: you patch the OS, install Caddy, renew certs, harden SSH | Good fallback if the owner already has a Hetzner account |
| Render / Railway container | $5–7 | Similar | No cheaper, no advantage for one SQLite-backed process |
| Cloudflare Workers | $0–5 | No | Cannot run FastAPI + SQLite without a ledger rewrite (ADR-0002 Option B) |
| Run locally only, share via a tunnel | $0 | Yes | Tunnel URL changes and depends on the owner's laptop staying awake for the whole judging window |
| No hosting at all | $0 | — | Then the "live demo URL" deliverable is not met; judges would rely on the notebook and local run instructions |

## Deployment process (about 20 minutes, after approval)

1. **Approve the expense** (see `reports/phase-2d-owner-checklist.md`, item H1).
2. Install `flyctl` and sign in: `brew install flyctl && fly auth signup` (or `fly auth login`).
3. From `~/aifurgood`: `fly launch --no-deploy --copy-config --name pawdividend --region sin`. Confirm it keeps the repository `fly.toml` and creates **no volume** and **no Postgres**.
4. Deploy: `fly deploy`. The health check on `/api/health` must pass before the machine is promoted.
5. Set the hostname: `fly certs add pawdividend.elasticbanana.com`. Add the DNS records it prints at the owner's DNS provider (an `AAAA`/`A` or `CNAME` record for the hostname; this is a DNS change and is an owner action).
6. Confirm the certificate is issued: `fly certs show pawdividend.elasticbanana.com`.
7. Smoke-test from a clean browser:
   - `https://pawdividend.elasticbanana.com/` loads with a valid certificate and the sandbox banner visible.
   - `https://pawdividend.elasticbanana.com/api/health` returns 200 JSON.
   - Cookies carry `Secure`; `http://` redirects to `https://`.
   - Complete one donor gift and one sponsor preview as in the demo storyboard.
8. Record the deployed commit (`PAWDIVIDEND_COMMIT_SHA` in `fly.toml` `[env]` or `fly secrets set`) so `/version.json` matches the release manifest.

### Security controls already in the code (G5 items)

| Gate item | How it is satisfied |
|---|---|
| TLS | Fly proxy, automatic certificate |
| `Secure` cookies | `PAWDIVIDEND_SECURE_COOKIES=1` set in the Dockerfile |
| Host validation | `PAWDIVIDEND_TRUST_FORWARDED_FOR=1` only behind the proxy; origin remains loopback-only locally |
| Container limits | One machine, 512 MB / 1 shared CPU, no volume, non-root user (`uid 10001`), read-only code layer |
| Rate limits | Per-client session cap (3), 6 workspace creations/min, 1,800 s TTL, `Retry-After` — sized for ~5 judges |
| OS image | `python:3.12-slim`, single-stage, no compiler toolchain, `requirements-serving.txt` pinned (20 packages); re-pull the base image at deploy time to pick up patches |
| Analytics | **Deferred** as instructed: no Site ID is set, so the analytics script stays inert |

## Teardown (one command, stop all charges)

```bash
fly apps destroy pawdividend          # deletes the app, machine and certificate
# remove the DNS record for pawdividend.elasticbanana.com at the DNS provider
```

Confirm in the Fly dashboard that no machines or volumes remain. The demo has no persistent data to export.

## What could go wrong

| Risk | Mitigation |
|---|---|
| Owner declines any expense | Fall back to local run (`.\.venv/bin\python scripts\run_pawdividend_app.py`) plus the notebook and a recorded video; note in the write-up that no hosted URL is provided |
| Machine restarts mid-judging | Sessions are disposable; judges simply reload and the deterministic seed reappears |
| Abuse or scanner traffic | Per-client caps in `sandbox.py` already bound work; `X-Robots-Tag: noindex` is set; no analytics or external calls are made |
| Certificate problem | `fly certs show` diagnostics; the app is reachable via the `*.fly.dev` hostname meanwhile |
