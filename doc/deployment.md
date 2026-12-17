# PawDividend local deployment and rollback runbook

**Status (Phase 2C):** nothing is deployed. Public deployment, DNS changes, paid infrastructure and competition submission are blocked pending the owner release-approval gate. This runbook records the intended path so the gate decision is concrete.

## Local run

```bash
uv sync --python 3.12            # research environment (tests, training, benchmarks)
uv run python scripts/29_generate_brand_assets.py   # deterministic social card + icons
uv run python scripts/26_train_advisory_adoption_model.py  # optional: re-fit advisory comparator
uv run python scripts/run_pawdividend_app.py     # http://127.0.0.1:8000
```

Runtime-only install (no research stack):

```bash
python3.12 -m venv .venv-serve && . .venv-serve/bin/activate
pip install -r requirements-serving.txt
python scripts/run_pawdividend_app.py --host 127.0.0.1 --port 8000
```

## Build and verify the release artifact locally

```bash
uv run python scripts/30_build_release_artifact.py           # writes dist/ + runtime manifest
uv run python scripts/31_verify_release_candidate.py         # hashes, exclusions, leaks, secrets
uv run pytest -q                                             # full suite
python ~/elasticbanana/tools/web_standard_check.py check-build \
  --dist dist --origin https://pawdividend.elasticbanana.com --no-require-analytics --browser
```

## Deployment gates (all currently closed)

| Gate | Requirement | State |
|---|---|---|
| G1 tests | Full pytest suite green | Open (local) |
| G2 manifest | `scripts/31_verify_release_candidate.py` exit 0 on the exact artifact | Open (local) |
| G3 rights | Owner-confirmed contributor rights, `LICENSE`, `LICENSE-DOCS`, third-party notices | **Blocked** – owner confirmation needed |
| G4 web standard | WPS-01…WPS-28 matrix complete; `check-build --browser` zero errors; CFLab Site registered by owner | **Blocked** – site registration and hosting decision are owner actions (WPS-23 forbids touching shared infrastructure) |
| G5 hosting | TLS termination with `PAWDIVIDEND_SECURE_COOKIES=1`, `PAWDIVIDEND_TRUST_FORWARDED_FOR=1` only behind a trusted proxy, container memory/CPU limits | **Blocked** – no infrastructure authorized |
| G6 competition | Authoritative Kaggle rules supplied and read; eligibility confirmed | **Blocked** – documents not yet supplied |
| G7 release decision | Owner signs the approval packet | **Blocked** |

## Environment variables

See `.env.example`. All are optional locally. `PAWDIVIDEND_LIVE_MODE=1` aborts startup by design; never set it.

## Gated CI deployment plan

`.github/workflows/ci.yml` runs `validate` on every push and pull request (tests, web-standard check, artifact verification, secret scan) and contains a **disabled** `deploy` job that requires an explicit `workflow_dispatch` with `deploy_production=true` on `main` **and** repository variable `PAWDIVIDEND_DEPLOY_ENABLED=true`. No deployment target is configured; the job is documentation of the gate, not a live pipeline.

## Rollback procedure

1. **Code and assets roll back together.** Redeploy the previous validated commit through the same gated workflow (or, once a container image registry exists, redeploy the prior immutable image tag). Never roll back by editing files on the host.
2. **No DNS changes during rollback.** Serve the previous version on the same hostname; DNS is managed out of band and is not part of a rollback.
3. **Workspace state is disposable.** Each sandbox workspace is a temporary copy of the deterministic seed; a restart or rollback invalidates open workspaces by design. Tell judges to reload the link.
4. **Schema.** Workspace databases are created from `db.py` at startup; there are no remote migrations. If a persistent store is introduced later, record a restore point before any schema change and fail closed on non-additive migrations.
5. **Verification after rollback.** `GET /version.json` must report the expected commit, `GET /api/health` must show `live_fundraising_enabled: false`, and `tools/web_standard_check.py check-live --url https://pawdividend.elasticbanana.com --expected-commit <sha>` must exit 0.

## Operational notes

- Single worker by design: the workspace registry is in-process. A second worker or a restart drops open workspaces (they are disposable and seeded from code).
- Logs must never contain cookies, capability tokens or request bodies. The server logs exception classes only.
- The server never imports LightGBM, ONNX Runtime or Torch; the advisory comparator is pure Python.
