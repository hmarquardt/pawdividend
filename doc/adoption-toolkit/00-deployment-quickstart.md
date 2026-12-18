# Deployment quickstart — running PawDividend for your own organization

This is the short path for a technical volunteer or small IT provider to stand up PawDividend in **simulation mode** for a pilot. It assumes you have read `doc/deployment.md` and `doc/hosting-recommendation.md`. Nothing here enables real payments; live fundraising stays locked until you complete `doc/live-operation-approval-checklist.md` with your own counsel and accountant.

## Before you start — four decisions

1. **Who is the named charity operator?** The person who approves needs, closes campaigns and checks reconciliation.
2. **Which legal entity owns the campaign?** Registration, donor disclosures and receipts belong to your organization. Independent rescuers must be administered by a verified partner charity.
3. **What is the first pilot scope?** One currency, a small set of states/categories, and a handful of documented needs.
4. **Which sponsor pool will you simulate?** Start small (e.g. RM 500–1,000, 1:1, RM 50–100 cap per gift, two weeks) and agree the unused-funds option in writing.

If you only want to explore first, open the reference simulation at https://pawdividend.elasticbanana.com/ (no real payments).

## 1. Run it locally (5 minutes)

Requirements: Python 3.12 and `uv` (or plain `pip`).

```bash
cd pawdividend
git clone <your-fork-url> && cd pawdividend
uv venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
uv pip install -r requirements-serving.txt
python scripts/run_pawdividend_app.py     # http://127.0.0.1:8000
```

The page opens as a **donor**. Use **Active Role** (top right) to act as sponsor, shelter/rescuer or charity operator. Data is synthetic and disposable.

## 2. The settings that matter

| Environment variable | Default | Set it when |
|---|---|---|
| `PAWDIVIDEND_PORT` | `8000` | Your proxy expects another port |
| `PAWDIVIDEND_HOST` | `127.0.0.1` | Behind a container or reverse proxy |
| `PAWDIVIDEND_SECURE_COOKIES` | `0` | Your site is served over HTTPS |
| `PAWDIVIDEND_TRUST_FORWARDED_FOR` | `0` | A trusted proxy sends `X-Forwarded-For` |
| `PAWDIVIDEND_MAX_SESSIONS` / `..._PER_CLIENT` | `24` / `3` | You expect more than a handful of concurrent visitors |
| `PAWDIVIDEND_SESSION_TTL_SECONDS` | `1800` | You want idle workspaces recycled sooner or later |
| `PAWDIVIDEND_ANALYTICS_SITE_ID` | unset | You have registered an analytics site; leave unset to stay inert |
| `PAWDIVIDEND_STORAGE_BACKEND` | `sqlite` | Almost always leave it. `cloudflare_do_emulator` is a test harness for the Durable Object adapter; see `doc/data-portability.md` |

**Never** set `PAWDIVIDEND_LIVE_MODE=1`: the application refuses to start in live mode by design.

## 3. Container or Cloudflare deployment (optional)

Two documented paths exist for a pilot:

- **Cloudflare Python Workers (the reference deployment used for the live demo)** — a Worker with one SQLite-backed Durable Object per workspace; follow `doc/cloudflare-release-runbook.md` and `deploy/cloudflare/`. The public simulation demo at https://pawdividend.elasticbanana.com/ runs this way (health-checked 2026-12-18).
- **Container fallback** — the repository includes a `Dockerfile` (single `uvicorn` process, non-root user, health check at `/api/health`) and a `fly.toml` skeleton for a small Fly.io machine (≈ US$3–5/month; documented, not deployed). Both are free of secrets.

```bash
docker build -t pawdividend .
docker run --rm -p 8000:8000 -e PAWDIVIDEND_SECURE_COOKIES=0 pawdividend
```

For a public pilot, follow the chosen runbook: TLS at the proxy, no database service, no volume. Sandbox workspaces are temporary and disappear on restart — that is intended.

**Moving data in or out.** Workspaces are disposable, but nothing is locked to one provider: export and restore a workspace (SQL bundle, or the per-object Cloudflare export) with verification of record counts, currency balances and reconciliation — procedure in `doc/data-portability.md`. The preferred hosted path is Cloudflare Python Workers (`doc/cloudflare-compatibility-spike.md`, `deploy/cloudflare/`); the container/host path in `doc/hosting-recommendation.md` remains a supported fallback.

## 4. What to check before inviting anyone

1. `https://your-host/api/health` returns `200`.
2. The sandbox banner is visible and the footer says "Simulated sandbox only".
3. A donor gift produces a receipt headed **SIMULATED PROTOTYPE ACKNOWLEDGMENT**.
4. Operator tab shows Reconciliation **PASS** after a gift, a match and a campaign close.
5. Two browsers do not see each other's workspace (open in a private window).
6. `robots.txt` disallows indexing while you pilot.

## 5. Day-to-day operation

- **Reset a demo workspace:** Operator & Audit → *Reset this workspace* (only that workspace).
- **Export the ledger:** Operator & Audit → *Export Ledger CSV*; reconcile to PASS before sharing.
- **Backups:** there is nothing durable to back up in simulation mode. Once you consider real funds, stop and use `doc/live-operation-approval-checklist.md` — a real deployment needs a real accounting system, not SQLite temp files.
- **Upgrades:** pull, rebuild, redeploy; sessions simply start fresh.

## 6. Support boundary

Elastic Banana publishes PawDividend as an open-source reference implementation. It is **not** a hosted service, fiscal sponsor or fundraising operator, and the toolkit is **not legal, tax, accounting or regulatory advice**. Your organization owns its fundraising registration, donor disclosures, receipts and money handling.
