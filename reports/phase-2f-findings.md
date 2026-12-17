# PawDividend Phase 2F findings — real Workers runtime validation and release preparation

**December 17, 2026 · local runtime validation. Nothing deployed, pushed, provisioned or submitted.** The standalone FastAPI + SQLite deployment is unchanged and remains the default; business logic is shared.

## 1. Results at a glance

| Check | Result |
|---|---|
| Real local Workers runtime validation (`pywrangler dev` → workerd, SQLite-backed Durable Objects, Static Assets, real Python Workers) | **30 / 30 checks passed** (`scripts/40_workers_runtime_validation.py`, `artifacts/public/phase2f_workers_runtime_validation.json`) |
| Repository test suite (`pytest -q`) | **117 passed** (110 + 7 new `tests/test_phase2f_workers_compat.py`) |
| Release verifier | **passed** — 51 runtime files hash-verified, 0 leaks |
| Cold first request to a new Durable Object (Pyodide boot + FastAPI/numpy/Pillow/cryptography import + 152-statement seed) | **1,341 ms** |
| Warm request latency (median of 26 calls, several writes) | **9 ms** |
| Five concurrent users (session + bootstrap + matched gift each) | **333 ms** total |
| Worker bundle | 2,371 modules, ≈35 MB uncompressed (≈14 MB vendored pyodide wheels) |

## 2. Runtime blockers found and resolved

| Blocker | Resolution |
|---|---|
| `resource` / `psutil` missing (POSIX-only, in `aifurgood.governance`) | Optional imports; memory helpers raise where unavailable |
| `numpy`, `Pillow`, `cryptography` not in Worker bundle | Added to `deploy/cloudflare/pyproject.toml`; Pyodide 0.29.5 provides all three wheels via `pywrangler sync` |
| DO SQL rejected the seed (`syntax error near CREATE`) | `portable_dump_statements` terminates every statement with `;`; seed splits back to exactly 152 statements |
| `asgi.entrypoint()` returns a class | Worker instantiated `entry(self.ctx, self.env)` |
| `can't start new thread` (Starlette runs sync endpoints in an anyio threadpool) | `starlette.concurrency.run_in_threadpool` replaced with an inline awaitable before FastAPI imports (safe: one Durable Object serialises requests) |
| Advisory artifact unreadable (no filesystem) | `AdoptionOutcomeComparator` falls back to generated `advisory_artifact.ADVISORY_MODEL_JSON`; bundled by `scripts/41_stage_cloudflare_worker.py` |
| Portrait decode would crash without a filesystem | `estimate_photo_quality` returns `has_photo: true, rule_score: null, photo_note` when the file is absent |
| Every request minted a new workspace (Secure cookie not sent over plain http locally) | Worker sets `Secure` only when the request scheme is `https`; robust cookie header parsing |

## 3. What was validated on the runtime

Static Assets (`/`, `/static/app.js`, `/version.json`, `/api/health`) · session cookie → `WORKSPACE.getByName(token)` Durable Object · donor gift (matched 5000, receipt donor 5000 + sponsor 5000 separately, watermark, `official_tax_receipt: 0`) · idempotent replay returns same contribution · failed payment → no receipt, no match · `live` outcome refused (422) · sponsor preview with EXP-008 disclaimer + new campaign · rescuer animal intake with advisory comparator (`band_label`) · funding need pending review · operator approval · official tax receipt toggle refused (400) · reconciliation PASS · reversal correction notice (−5000) · early campaign close with reversion grants · reconciliation PASS after · CSV/JSON exports · second cookie jar gets an isolated workspace · **5 concurrent users** each with own workspace and matched gift · **actual workerd Durable Object SQLite file exported**, `PRAGMA integrity_check = ok`, restored into a fresh standalone SQLite database: 10 table counts, MYR/USD bucket balances, reconciliation all matched and equalled the live HTTP reconciliation.

## 4. Release preparation

- `doc/cloudflare-release-runbook.md` — preconditions, manual and gated CI/CD deploy, custom-domain attach, revision verification (`/version.json` commit == deployed SHA, `/api/health` live fundraising disabled, security headers), post-deploy checks including the real `cf durable-objects export`, teardown (`wrangler delete --name pawdividend`, remove DNS record), rollback, remaining limitations.
- `.github/workflows/ci.yml` — new `deploy_cloudflare` job, inactive unless `PAWDIVIDEND_DEPLOY_ENABLED=true` + `workflow_dispatch deploy_production=true` + `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID` secrets; existing `deploy` job still fails closed. YAML validated (jobs: validate, deploy, deploy_cloudflare).
- `deploy/cloudflare/README.md` — working local run/validate commands; `scripts/41_stage_cloudflare_worker.py` stages runtime modules + advisory artifact; staged directories are gitignored.
- Exclusions preserved: `scripts/31` (51 runtime files, 206 restricted identifiers sampled, 0 leaks) and `scripts/32` pass; no competition data, restricted weights, credentials or private artifacts in the Worker bundle (synthetic seed + public-domain Austin comparator only).
- Standalone path untouched: `requirements-serving.txt`, `Dockerfile`, `PAWDIVIDEND_STORAGE_BACKEND=sqlite`; `doc/data-portability.md` now notes the verified local DO export.

## 5. Not done — needs explicit owner authorization

1. Initial **private** GitHub push to `hmarquardt/pawdividend` (runbook ready, not executed; manifest `push_authorized: false`).
2. Cloudflare provisioning and **public deployment** of `pawdividend.elasticbanana.com` (Workers paid plan ≈ US$5/month).
3. Live `cf durable-objects export` test, production limits/memory/CPU measurement, DNS/TLS check.
4. Competition materials and submission (unchanged from Phase 2D).

See `reports/phase-2f-owner-checklist.md`.
