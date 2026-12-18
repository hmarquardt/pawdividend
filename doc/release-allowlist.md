# PawDividend release allowlist and artifact policy

**Phase 2C, updated Phase 2E.** This document defines exactly what may enter the runtime deployment tree and what may never enter it. The machine-readable form is `artifacts/public/phase2c_runtime_release_manifest.json`, produced by `scripts/30_build_release_artifact.py` and verified by `scripts/31_verify_release_candidate.py`.

## Runtime allowlist (server + static surface)

- `src/pawdividend/*.py` — server modules reachable from the launcher (`app`, `sandbox`, `ledger`, `reconciliation`, `receipts`, `charity_admin`, `eligibility`, `privacy`, `intelligence`, `advisory`, `care_runway`, `sustainability`, `payment_adapter`, `allocation_research`, `db`, `config`, `demo_data`, `storage`, `portability`, `__init__`).
- `src/aifurgood/{__init__,config,governance}.py` — shared helpers imported by the server.
- `src/pawdividend/static/{index.html,app.js,analytics.js,styles.css,sw.js,manifest.json,social-card.png,icon-192.png,icon-512.png}` and the 16 procedurally generated `demo_images/pet_*.png` fixtures.
- `src/pawdividend/models/austin_advisory_adoption_30d.json` — the exported public-domain advisory comparator.
- `src/pawdividend/models/care_runway_release_v1.json` — the Phase 6B multi-shelter care-runway planning artifact (Austin public domain, Long Beach CC BY 4.0, Louisville PDDL; Sonoma and Dallas not used for training).
- `scripts/run_pawdividend_app.py`, `requirements-serving.txt`, `LICENSE`.
- An optional static preview surface (`dist/`) for the web-standard validator.

## Deployment support files (added Phase 2D)

The container build uses three repository files that are **not** part of the 51-file runtime manifest and contain no secrets:

- `Dockerfile` — `python:3.12-slim`, installs `requirements-serving.txt`, copies only `src/aifurgood`, `src/pawdividend` and `scripts/run_pawdividend_app.py`, runs as non-root `uid 10001`.
- `.dockerignore` — excludes `.git`, `.venv`, `data`, `artifacts/`, `dist`, `notebooks`, `reports`, `tests`, `skills` and databases from the build context.
- `fly.toml` — single machine, `force_https`, health check on `/api/health`, no volume. See `doc/hosting-recommendation.md`. Nothing has been deployed.

## Cloudflare spike files (added Phase 2E, not deployed)

`deploy/cloudflare/{worker.py,wrangler.jsonc,pyproject.toml,seed_data.py,README.md}` are the Cloudflare Python Worker spike skeleton. They are **not** part of the runtime manifest, contain no account id or token, and have never been executed on Cloudflare. `deploy/cloudflare/seed_data.py` is a generated copy of the synthetic demo seed (no restricted data). See `doc/cloudflare-compatibility-spike.md`.

## Never in the deployment tree

| Excluded | Reason |
|---|---|
| `data/` (competition archives, Karlan–List replication data) | Restricted competition terms and raw research records; `.gitignore`d |
| `artifacts/private/` (splits, linkage manifest, ONNX, LightGBM dumps) | Private record-level outputs and restricted-weight artifacts; `.gitignore`d |
| `notebooks/`, `reports/`, `research/`, `doc/`, `tests/`, `.github/` | Public documentation is published only after approval; not part of the running service |
| Any `.db`, `.sqlite`, `.parquet`, `.npy`, `.onnx`, `.pt`, `.pkl`, archive, `.env*` | Workspace state, training artifacts, credentials |
| `skills/`, `AGENTS.md`, `publishing-registry.json`, `release-checklist.json` | Elastic Banana internal material (WPS-19) |

## Rules enforced by tooling

1. `scripts/30_build_release_artifact.py` refuses to allowlist a path whose segments include `data`, `.git`, `.venv`, `notebooks`, `reports`, `skills`, `tests`, or a forbidden suffix (`.db`, `.onnx`, `.md`, `.pkl`, `.npy`, `.env`, archives), or anything under `artifacts/private`.
2. `scripts/31_verify_release_candidate.py` re-hashes every allowlisted file, re-checks the exclusions, checks `dist/` hygiene (no Markdown, notebooks, reports, data, databases), runs a restricted-identifier leak scan when the local archives are present, and fails on any secret pattern.
3. `tests/test_phase2c_release_and_docs.py` pins both behaviours in CI.

## Serving dependency lock

`requirements-serving.txt` is committed at the repository root (20 pinned packages: FastAPI stack, Uvicorn, Pillow, NumPy, cryptography, psutil and transitive requirements). `scripts/23_stage_sandbox_candidate.py` resolves the same lineage from installed metadata; the committed file makes the runtime reproducible without re-resolving. The research environment remains `pyproject.toml` + `uv.lock` and is **not** deployed.

## Advisory model artifact

`austin_advisory_adoption_30d.json` derives only from City of Austin public-domain records. It contains no PetFinder.my data, no competition identifiers and no restricted weights, and is covered by the repository MIT license with provenance recorded inside the artifact and in `research/model-license-register.md`.

## Care-runway planning artifact (Phase 6B)

`care_runway_release_v1.json` (~336 KB) is a compact pure-Python tree ensemble trained only on Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) harmonized shelter episodes. Sonoma County and Dallas records were **not** used for training; they served only as external evaluation domains where their terms permit, and their outcomes were already examined in Phase 6A.1 (not prospective holdouts). No PetFinder.my data, no restricted weights and no row-level records are included. Scoring is pure Python standard library (~2.4 ms per profile) with no paid API. See `doc/care-runway-model-card.md`.
