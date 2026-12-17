# Cloudflare release runbook (gated — NOT authorised yet)

**Status: prepared, not authorised, not executed.** This runbook is the concrete path from the validated local Worker (`doc/cloudflare-compatibility-spike.md`, 30/30 local checks) to `https://pawdividend.elasticbanana.com`. It must not be run until the owner has (a) ticked the seven confirmations in `doc/provenance-confirmation-checklist.md`, (b) authorised the initial **private** push to `hmarquardt/pawdividend` (`doc/private-push-runbook.md`) and (c) explicitly authorised Cloudflare resource provisioning and a public sandbox deployment. Prior architectural approval is not deployment authorisation.

## Preconditions

1. Rights/provenance confirmed and recorded in `doc/contributor-provenance.md`.
2. Repository pushed **private** to `hmarquardt/pawdividend`; `scripts/32_git_history_audit.py` passes; no restricted data, weights or credentials present (`scripts/31_verify_release_candidate.py`).
3. Existing Elastic Banana Cloudflare account and `elasticbanana.com` zone available; `CLOUDFLARE_API_TOKEN` (Workers Scripts Edit) and `CLOUDFLARE_ACCOUNT_ID` available in the operator session / GitHub secrets — never committed.
4. Owner accepts the cost estimate: Workers paid plan **US$5/month** plus Durable Object SQLite usage (requests, row reads/writes, storage). For ~5 concurrent judges the charge is expected at or near the plan minimum; no D1, KV, R2 or Containers are created. Check the Cloudflare dashboard billing before confirming.

## Option A — manual, from a clean checkout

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

3. Attach the custom domain in the Cloudflare dashboard: Workers & Pages → `pawdividend` → Settings → Domains & Routes → **Add Custom Domain** → `pawdividend.elasticbanana.com`. This creates the DNS record and certificate. Custom domains/routes are deliberately **not** in `wrangler.jsonc` so a routine deploy cannot hijack hostnames.

4. Verify (see below), then hand the URL to the owner.

## Option B — gated CI/CD (`deploy_cloudflare` job)

`.github/workflows/ci.yml` contains a `deploy_cloudflare` job that only runs when **all** of these are true: manual `workflow_dispatch`, input `deploy_production=true`, branch `main`, repository variable `PAWDIVIDEND_DEPLOY_ENABLED=true`, environment `production`. It builds `dist/`, verifies the artifact, stages the Worker, dry-runs, deploys, then checks `/version.json` commit equals `github.sha` and `/api/health` still reports live fundraising disabled. It needs secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. The pre-existing `deploy` job still fails closed and is unused.

## Revision verification (after any deploy)

```bash
curl -s https://pawdividend.elasticbanana.com/version.json   # commit == deployed SHA, mode == sandbox_simulated_only
curl -s https://pawdividend.elasticbanana.com/api/health     # live_fundraising_enabled == false
curl -sI https://pawdividend.elasticbanana.com/api/bootstrap | grep -i 'strict-transport\|x-frame\|content-security'
```

`PAWDIVIDEND_COMMIT_SHA` must be set to the deployed commit when building `dist/` (the CI job sets it from `github.sha`); the Worker serves `version.json` from the built assets.

## Post-deployment checks (required before the URL is shared)

1. Run `python scripts/40_workers_runtime_validation.py --base-url https://pawdividend.elasticbanana.com` (adjusts state-dir export section: skip the local export step, run the real export below).
2. **Real Durable Object export:** `cf durable-objects export --worker pawdividend --class WorkspaceDurableObject --name <session-token> --output ws.sqlite` (beta; `cf` 1.0). Confirm `main.sqlite`/`main.sqlite-wal`, `BOOKMARK.txt`, no `INCOMPLETE.txt`; restore into standalone SQLite and compare fingerprints — procedure `doc/data-portability.md` §B.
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

Because each workspace is a disposable Durable Object seeded from deterministic synthetic data, there is no backup step. Export first (step 2 above) if you want to keep any workspace.

## Rollback

Re-deploy the previous validated commit with the same commands (Worker versions are immutable in Cloudflare and the dashboard keeps version history). DNS/custom domain is unchanged during rollback. Workspaces are disposable; tell judges to reload.

## Remaining limitations at deployment time

- Multi-statement atomicity: real Durable Objects commit each `sql.exec` atomically and `BEGIN IMMEDIATE` is stripped by the adapter; wrap write handlers in `ctx.storage.transactionSync` before relying on all-or-nothing multi-statement writes (documented in `doc/cloudflare-compatibility-spike.md`).
- Export API is beta (docs draft) — verify flags with `--dry-run` and re-test.
- Remote cold-start, memory and CPU limits are unmeasured; confirm in the Cloudflare dashboard on first deploy.
