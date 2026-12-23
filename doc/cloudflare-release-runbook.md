# Cloudflare release runbook — live deployment and future redeploy (gated)

**Current live deployment (verified 2026-12-23):** `https://pawdividend.elasticbanana.com/` serves deployed **code revision `06cb9ab6c484a8d4030ed6ca9aebc3491c77f227`** (Cloudflare Worker version `46c42184-68da-4a84-a653-13061a4f4e60`), `mode: sandbox_simulated_only`, `live_fundraising_enabled: false`. The application is **feature-frozen through competition judging**; do not redeploy before submission or judging unless the owner explicitly authorises recovery. Deployment history is recorded in `reports/phase-3-deployment.md`, `reports/phase-3-closeout.md`, `reports/phase-4.1-deployment-correction.md` and `reports/phase-6c-findings.md`.

**Purpose of this runbook:** the concrete owner-authorised path for a future Cloudflare Workers deployment or recovery. It has been executed successfully on the existing Elastic Banana account and custom domain. Keep the deployed revision frozen for the competition; the current demo is already live and verified.

## Preconditions for a future redeploy

1. Rights/provenance confirmed and recorded in `doc/contributor-provenance.md`.
2. Repository available at `hmarquardt/pawdividend`; `scripts/32_git_history_audit.py` passes; no restricted data, weights or credentials present (`scripts/31_verify_release_candidate.py`).
3. Existing Elastic Banana Cloudflare account and `elasticbanana.com` zone available; `CLOUDFLARE_API_TOKEN` (Workers Scripts Edit) and `CLOUDFLARE_ACCOUNT_ID` supplied by the operator outside the repository — never committed.
4. Owner accepts the cost estimate: Workers paid plan **US$5/month** plus Durable Object SQLite usage (requests, row reads/writes, storage). For ~5 concurrent judges the charge is expected at or near the plan minimum; no D1, KV, R2 or Containers are created. Check the Cloudflare dashboard billing before confirming.

## Option A — manual, from a clean checkout (owner action)

```bash
# 1. validate the exact commit
uv run pytest -q
uv run python scripts/30_build_release_artifact.py
uv run python scripts/31_verify_release_candidate.py
uv run python scripts/41_stage_cloudflare_worker.py

# 2. dry-run and deploy from the Worker project
cd deploy/cloudflare
uv sync && uv run pywrangler sync
npx --yes wrangler@4 deploy --dry-run --outdir .wrangler/dry-run
npx --yes wrangler@4 deploy
```

3. Attach the custom domain in the Cloudflare dashboard if it is not already attached: Workers & Pages → `pawdividend` → Settings → Domains & Routes → **Add Custom Domain** → `pawdividend.elasticbanana.com`. Custom domains/routes are deliberately **not** in `wrangler.jsonc` so a routine deploy cannot hijack hostnames.

4. Verify (see below), then hand the URL to the owner.

Do not redeploy for the competition submission: the frozen revision `06cb9ab6` is the evidence revision referenced by the write-up, video and verification artifacts.

## Option B — gated CI/CD (`deploy_cloudflare` job)

`.github/workflows/ci.yml` contains a `deploy_cloudflare` job that only runs when **all** of these are true: manual `workflow_dispatch`, input `deploy_production=true`, branch `main`, repository variable `PAWDIVIDEND_DEPLOY_ENABLED=true`, environment `production`. It builds `dist/`, verifies the artifact, stages the Worker, dry-runs, deploys, then checks `/version.json` commit equals `github.sha` and `/api/health` still reports live fundraising disabled. It needs secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. The pre-existing `deploy` job still fails closed and is unused.

**Configuration status (checked 2026-12-23):** the repository has no Actions variables or secrets configured for deployment (`gh variable list` and `gh secret list` are empty), so the CI job stays dormant. This is intentional and **not a competition submission blocker**: the live demo is already deployed and frozen, and no judge credentials are required. A future owner wanting one-click CI deployment would create a scoped API token and set the `PAWDIVIDEND_DEPLOY_ENABLED` variable plus the two secrets.

## Revision verification (after any deploy)

```bash
curl -s https://pawdividend.elasticbanana.com/version.json   # commit == deployed SHA, mode == sandbox_simulated_only
curl -s https://pawdividend.elasticbanana.com/api/health     # live_fundraising_enabled == false
curl -sI https://pawdividend.elasticbanana.com/api/bootstrap | grep -i 'strict-transport\|x-frame\|content-security'
```

`PAWDIVIDEND_COMMIT_SHA` must be set to the deployed commit when building `dist/` (the CI job sets it from `github.sha`); the Worker serves `version.json` from the built assets. `scripts/44_verify_deployed_revision.py` confirms that any later commits touch documentation/evidence only and no runtime-allowlist file changed.

## Post-deployment checks (required before sharing a new URL)

1. Run `python scripts/40_workers_runtime_validation.py --base-url https://pawdividend.elasticbanana.com --skip-local-export`.
2. **Real Durable Object export (when migration/backup is wanted):** `cf durable-objects export --worker pawdividend --class WorkspaceDurableObject --name <session-token> --output ws.sqlite` (beta; `cf` 1.0). Confirm `main.sqlite`/`main.sqlite-wal`, `BOOKMARK.txt`, no `INCOMPLETE.txt`; restore into standalone SQLite and compare fingerprints — procedure `doc/data-portability.md` §B. Export reads durable (cold) storage and can lag writes by ~63–65 s; verify freshness by content (contribution id/idempotency key, receipt, ledger postings, per-currency balances, reconciliation), not by file size.
3. Run the four persona journeys in a browser and on a phone (Pixel 9a) and confirm two browsers get independent workspaces.
4. Confirm `Sec-Fetch`/CSP/HSTS headers and that robots is noindex for `/api/*`.

## Teardown (stop all charges)

```bash
# 1. remove the Worker, its Durable Object classes and their SQLite data
cd deploy/cloudflare && npx --yes wrangler@4 delete --name pawdividend
# 2. remove the custom domain binding in the dashboard if it was attached
#    (Workers & Pages -> pawdividend is gone; remove the DNS record for pawdividend if it remains)
# 3. if the account was created only for this demo, cancel the Workers paid plan in Billing
```

Because each workspace is a disposable Durable Object seeded from deterministic synthetic data, there is no backup step. Export first (step 2 above) if you want to keep any workspace. **Do not teardown while the competition is live through judging.**

## Rollback

Re-deploy the previous validated commit with the same commands (Worker versions are immutable in Cloudflare and the dashboard keeps version history). DNS/custom domain is unchanged during rollback. Workspaces are disposable; tell judges to reload. Rollback is an owner-only action and should not be done during the submission freeze without explicit owner approval.

## Resolved items and current limitations

- **Multi-statement atomicity — resolved (Phase 3).** Every synchronous FastAPI endpoint runs inside one `ctx.storage.transactionSync` callback (Worker inline-thread shim + `DurableObjectSqlAdapter.run_atomic`, scoped per Durable Object with a `ContextVar`); seeding is also atomic. Twelve fault-injection tests prove an exception at any write point leaves no partial postings, balance change or duplicate, and standalone SQLite keeps its own `BEGIN IMMEDIATE` transactions. Evidence: `tests/test_phase3_closeout.py`, `reports/phase-3-closeout.md`, `artifacts/public/phase3_live_validation.json`.
- **Export API is beta** (Cloudflare docs still draft); verify flags with `--dry-run` if using it again. Measured cold-storage lag ~63–65 s; content-based freshness verification is required.
- **Per-isolate memory and CPU / billing plan** are dashboard-only and not readable with the OAuth token; confirm in the Cloudflare dashboard if changing plan or traffic profile.
- **CI/CD deployment secrets** are not configured; the manual deployment path and frozen live demo are sufficient for the competition. This remains a future operational convenience item.
