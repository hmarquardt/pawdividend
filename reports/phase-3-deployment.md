# Phase 3 — demonstration deployment (Cloudflare Python Workers)

> **Superseded revision note:** the Worker was redeployed in the Phase 3 closeout (atomic transactions). Current deployed code revision is `82ba282`; see `reports/phase-3-closeout.md` and `artifacts/public/phase3_revision_state.json`. This file remains the record of the first deployment and its evidence.

**Date:** 2026-12-17. **Live URL:** https://pawdividend.elasticbanana.com/ (simulation only; live fundraising, real payments and official tax receipts remain disabled).

## 1. What was authorized and what was done

| Owner authorization | Action taken |
|---|---|
| Copyright attribution, publisher identity, MIT/CC BY, PawDividend branding and domain | Recorded in `doc/contributor-provenance.md` (dated entry) and `doc/provenance-confirmation-checklist.md`; exclusions unchanged (no third-party datasets, model weights or restricted materials published) |
| B1 — initial private GitHub push | Repository `hmarquardt/pawdividend` existed as an **empty PUBLIC** repo (created 2026-12-17T16:19Z). Before pushing it was set to **private** and re-verified (`gh repo view` = PRIVATE; unauthenticated `https://github.com/hmarquardt/pawdividend` → HTTP 404). `main` + tag `phase-2c-local-baseline` pushed at commit `4f7be08`; later Phase 3 commits pushed on top. Still private. |
| B2 — Cloudflare provisioning on existing account | Existing account `b1aa310aa0a1638d72b8b086a21e557c` (`elasticbanana` Worker already present) reused; no new account, no new subscription. Worker `pawdividend` created (existing paid entitlement assumed; OAuth token lacks `billing:write`, so plan state could not be read programmatically — confirm in dashboard). |
| B3 — custom domain | `pawdividend.elasticbanana.com` attached as a Workers **custom domain** via `wrangler.jsonc` `routes` (direct API `POST /workers/domains` with the wrangler OAuth token returned HTTP 405; the wrangler deploy path succeeded). DNS record + certificate created by Cloudflare. |
| B4 — public sandbox deployment | Deployed and verified (below) |
| B5 — gated CI/CD | `deploy_cloudflare` job remains gated by `PAWDIVIDEND_DEPLOY_ENABLED=true` + `workflow_dispatch deploy_production=true` + secrets `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID`. Owner must create a scoped API token (Workers Scripts Edit) and set the repo variable/secrets — an OAuth login cannot mint it here. |

Public repository release was **not** done: the GitHub repository remains private; making it public is still an owner decision.

## 2. Deployment facts

| Item | Value |
|---|---|
| Worker | `pawdividend` (Python Workers, FastAPI ASGI in SQLite-backed Durable Object `WorkspaceDurableObject`, Static Assets for `dist/`) |
| Deploy versions (sequence) | `8de78135` first deploy · `040b2bc4` custom domain route · `8a0be5a2` security headers wrapper · `72a296b5` storage sync attempt · **`21343d43-fa24-416f-a8df-4cb103556398` (final, deployed from commit `2fb78dc`)** |
| Worker startup time reported by wrangler | 471–672 ms across deploys |
| Bundle | 41.5 MiB uncompressed / 10.7 MiB gzip, 1,870 modules (after excluding local `.venv`/`.venv-workers`) |
| Durable Object namespace | `pawdividend_WorkspaceDurableObject` (`6267cb2f28894c53b619b5587e6d5688`, `use_sqlite: true`) in the existing account |
| Workers.dev URL | `https://pawdividend.hmarquardt.workers.dev` (also live) |
| Custom domain | `https://pawdividend.elasticbanana.com/` |
| `/version.json` commit | `2fb78dcb344cd836e352fe76a8176fbd3ddf5aae` — matches the deployed commit; verified live after the final deploy (subsequent commits only record evidence/docs) |
| Cost | Workers paid plan US$5/month + negligible DO SQLite usage (a handful of tiny objects). No D1/KV/R2/Containers. Teardown: `npx wrangler@4 delete --name pawdividend` + remove DNS record. |

### Blocker hit and fixed during deploy

First `pywrangler deploy` failed: **`Your Worker exceeded the uncompressed size limit of 63.9 MiB`** (88.3 MiB, 5,066 modules). Cause: `pywrangler`/wrangler bundled the project-local `.venv` and `.venv-workers` (≈42 MiB of tooling) in addition to `python_modules`. Removing both directories before `npx wrangler@4.175.0 deploy` produced a 41.5 MiB / 10.7 MiB-gzip bundle that deployed. Documented in `doc/cloudflare-release-runbook.md` and `deploy/cloudflare/README.md`.

### Code changes made for deployment

- `deploy/cloudflare/worker.py`: wraps every response (assets, API, session, health) with the standalone security header set — CSP (`CONTENT_SECURITY_POLICY`), HSTS, X-Frame-Options DENY, nosniff, Referrer-Policy, Permissions-Policy, COOP/CORP, and `X-Robots-Tag: noindex, nofollow` on `/api/*`; calls `ctx.storage.sync()` after each DO request (did not shorten export lag, kept harmless); `Secure` cookie only on https.
- `deploy/cloudflare/wrangler.jsonc`: `routes: [{ pattern: "pawdividend.elasticbanana.com", custom_domain: true }]`.

## 3. Live verification (evidence files)

| Check | Result | Evidence |
|---|---|---|
| Live runtime validation (`scripts/40 --base-url https://pawdividend.elasticbanana.com --skip-local-export`) | **25 / 25 passed** — static assets, session, donor gift + match + receipt separation, idempotent replay, failed payment, live payment refused (422), sponsor preview/campaign, rescuer intake + advisory comparator, operator approval, tax toggle refused (400), reconciliation PASS before/after reversal & early close with reversion grants, CSV/JSON exports, second-browser isolation, 5 concurrent users | `artifacts/public/phase3_live_validation.json` |
| TLS / headers | HTTPS 200; `/`, `/static/*`, `/api/*` carry CSP, HSTS `max-age=31536000`, X-Frame-Options DENY, nosniff, Referrer-Policy, Permissions-Policy, COOP/CORP; `/api/*` also `X-Robots-Tag: noindex, nofollow` | curl transcripts in this session; see runbook commands |
| Secure cookies | `POST /api/session` → `Set-Cookie: pawdividend_session=…; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=1800` | curl |
| `/version.json` | `commit` == deployed commit, `mode: sandbox_simulated_only` | curl |
| `/api/health` | `live_fundraising_enabled: false`, `mode: sandbox_simulated_only` | curl |
| **Real cloud export + standalone restore** (`scripts/42_cloud_export_restore.py`) | **17 / 17 passed**. REST export (`durable_object_name` + `jurisdiction=none`) returned zip `main.sqlite` + `main.sqlite-wal` + `BOOKMARK.txt`; no `INCOMPLETE.txt`; `PRAGMA integrity_check` ok; restored into fresh standalone SQLite: 10 table counts, MYR/USD bucket balances, reconciliation PASS, equal to live HTTP reconcile | `artifacts/public/phase3_cloud_export_restore.json` |
| 5 concurrent demonstration users | all 5 got own workspace + matched gift, wall clock 5.5 s (5 simultaneous cold Durable Objects) | `phase3_live_validation.json` timings |

### Measured production performance (from the live validation run)

| Measurement | Value |
|---|---|
| Cold first request to a brand-new Durable Object (Pyodide boot + imports + 152-statement seed + first response) | **≈ 4.3 s** (second new object: 3.9 s) |
| Warm request (same workspace, after cold start) | **≈ 75 ms** (bootstrap); typical mutation calls 100–800 ms incl. network |
| Five concurrent new users (5 cold objects at once) | **5.5 s** total |
| Worker startup time (wrangler deploy report) | 471–672 ms |
| Per-isolate memory / CPU | **not exposed** by wrangler/OAuth API; check Cloudflare dashboard → Workers metrics. Cold-start number above is the practical proxy. |

### Cloud export freshness — measured behaviour

The export API returns the object's **durable (cold) storage** state. Immediately after writes, the archive contained only an empty `main.sqlite` (4,096 B) and an empty `main.sqlite-wal` (32 B). The populated archive (214,926 bytes incl. ~210 KB WAL) appeared after **65.4 s of idle time** (8 attempts at ~8 s intervals). Poll until the WAL is non-trivial before restoring; do not treat an empty archive as an empty workspace. Recorded in `doc/data-portability.md` §Phase 3.

## 4. Remaining limitations / not verified

1. **Per-isolate memory and CPU** are not measurable from the CLI/OAuth token (billing/analytics scopes missing); check the dashboard. Observed cold start ≈ 4.3 s for a new workspace is driven by Pyodide boot + module imports + seed.
2. **Multi-statement atomicity:** the Durable Object adapter strips `BEGIN IMMEDIATE`; each `sql.exec` is atomic but a failure mid-request could leave earlier writes committed. Recommended hardening before relying on all-or-nothing multi-statement writes: wrap write handlers in `ctx.storage.transactionSync`. All validation flows ended consistent and reconciled.
3. `INCOMPLETE.txt` path of the export API was not triggered in our run (export was complete).
4. Bookmark/timestamp point-in-time export variants not exercised.
5. Cloudflare billing plan state could not be read with the OAuth token (`billing:write` missing scope) — confirm the existing Workers paid plan in the dashboard.
6. `PAWDIVIDEND_DEPLOY_ENABLED` and CI secrets (B5) are not configured; a scoped API token created by the owner is required.
7. Competition materials (official Kaggle pages), Pixel 9a manual checklist, notebook/video/write-up remain open owner actions. **No Kaggle submission was made.**
8. GitHub repository remains **private**; public release is a separate owner decision.

## 5. Final state

- Final Worker version `21343d43-fa24-416f-a8df-4cb103556398` (commit `2fb78dc`); re-ran the live validation against it: **25/25 passed**; `/version.json` reports commit `2fb78dc`, `/api/health` reports `live_fundraising_enabled: false`, cookie is `Secure; HttpOnly; SameSite=Lax`, HSTS and X-Frame-Options present.
- GitHub `hmarquardt/pawdividend` is **private** and contains the full history through this commit.

## 6. Hands-on product review guide (≈5 minutes)

Open **https://pawdividend.elasticbanana.com/** in a fresh browser profile (first workspace creation takes ~4 s while the Durable Object boots; later actions are fast).

1. **Donor** — landing: banner states simulation-only; campaign strip shows active pools first. Pick *Kopi* (hind-limb fracture, RM 650 remaining) → checkout scrolls in → amount `25.00` → **Submit Sandbox Contribution** → receipt shows *Personal Gift RM 25.00* and *Sponsor Matched Separately RM 25.00*, watermark *SIMULATED PROTOTYPE ACKNOWLEDGMENT*, not valid for tax filing.
2. **Sponsor** — *Sponsor Builder* tab: **Preview Direct Grant vs Match** (see the EXP-008 disclaimer), then **Activate Simulated Campaign**.
3. **Shelter / rescuer** — top-right **Active Role → Rescuer**, *Rescuer Intake* tab: create a fictional profile (e.g. `Harimau`) → the panel shows the documented-care rules signal and the advisory comparator line *"Research comparison only: it never sets eligibility, priority or funding."* → submit a funding need (pending review).
4. **Charity operator** — role → *Charity Operator*: note the unverified organisation's approve button is disabled (*"Blocked: verify organisation first"*); approve your new need; **Reconciliation PASS**; optionally **Close matching early** with a reason and watch reversion grants, then reload *Reconciliation* again; **Export Ledger CSV**.
5. **Isolation check** — open the site in a private window: it gets a separate workspace (your new campaign/need is not there).
6. **Mobile** — open on the Pixel 9a; donor checkout, sponsor form and tabs should stack without horizontal scroll (`doc/physical-device-acceptance-checklist.md` is the fuller manual list).

What you should *not* be able to do: any real payment, live outcome, official tax receipt, or enabling tax receipts (400/422 by design).

## 7. Evidence index

| Evidence | File |
|---|---|
| Deployment record (this file) | `reports/phase-3-deployment.md` |
| Live validation 25/25 | `artifacts/public/phase3_live_validation.json` |
| Cloud export → standalone restore 17/17 | `artifacts/public/phase3_cloud_export_restore.json` |
| Local workerd validation 30/30 | `artifacts/public/phase2f_workers_runtime_validation.json` |
| Export/restore procedure + measured freshness | `doc/data-portability.md` |
| Cloudflare spike evaluation + Phase 3 results | `doc/cloudflare-compatibility-spike.md` |
| Deploy/teardown/verification runbook | `doc/cloudflare-release-runbook.md` |
| Worker project | `deploy/cloudflare/` |
| Live validation script | `scripts/40_workers_runtime_validation.py` |
| Cloud export/restore script | `scripts/42_cloud_export_restore.py` |
| Provenance confirmation | `doc/contributor-provenance.md` |

## 8. Closing status

**Done and verified:** private GitHub push of the full history; provenance recorded; Cloudflare Worker deployed on the existing account and custom domain; live validation 25/25 on the final version; real Durable Object export restored into standalone SQLite 17/17; headers/cookies/version/health checks; 117 repository tests passing; private repository in sync (`0332afb`).

**Awaiting you:** hands-on product review of the live URL; scoped Cloudflare API token + `PAWDIVIDEND_DEPLOY_ENABLED` for the gated CI job (B5); decision on making the repository public; dashboard confirmation of Workers plan and per-isolate metrics; the Phase 2D competition items (five official Kaggle pages, rules conflicts R1/R16, Pixel 9a checklist, notebook/video/write-up) — no submission without explicit approval.
