# Agent & Contributor Guidelines (`AGENTS.md`)

## Mission scope
Repository covers **Phase 0A/0B empirical research (complete)**, **Phase 1/2B sandbox prototype and remediation (complete)**, **Phase 2B-R independent reverification (complete)**, and **Phase 2C local release engineering (in progress)**. PawDividend is open-source hackathon software under Elastic Banana; it is not a commercial fundraising service and must not be presented as one.

- Live fundraising (`LIVE_FUNDRAISING_ENABLED = False`), real money, public deployment, domain purchases, remote Git pushes, competition submission and external LLM calls remain **STRICTLY PROHIBITED** unless explicitly authorized after satisfying `doc/live-operation-approval-checklist.md` and the owner release gate.
- Engineering standard: follow `hmarquardt/elasticbanana` `skills/web-project-standard/SKILL.md` (WPS-01…WPS-28) and `skills/publish-where-it-belongs/SKILL.md`. Compliance matrix: `doc/web-project-standard-compliance.md`. Never copy Elastic Banana internal material into this repository or `dist/`.

## Hard governance, privacy and financial controls
1. **Preserve originals:** never modify files in `data/` or initial research archives.
2. **Never expose restricted competition data:** zero competition JPEGs, `PetID`s, `RescuerID`s, Pawpularity `Id`s, pet names or descriptions in `src/pawdividend/`, `artifacts/public/`, `notebooks/` or `reports/`.
3. **Zero competition-trained weights in web serving:** the runtime uses documented welfare rules plus a public-domain Austin advisory artifact scored in pure Python; never import `lightgbm`, `onnxruntime` or `torch` from `src/pawdividend/`.
4. **Regulatory separation:** keep payment simulation, charity verification, ledger accounting, advisory scoring, receipts and privacy decoupled. Independent rescuers route through verified partner charities; official tax receipts stay locked (`0`); donor receipts exclude sponsor match.
5. **Evidence rigor:** tag `observed`, `derived`, `estimated`, `synthetic`, `hypothetical`; preserve `GLOBAL_SEED = 42`; never tune against the frozen 2021–2022 Austin evaluation cohort or the 2023–2025 holdout.
6. **Release gates:** nothing in `doc/release-allowlist.md` may be circumvented; `scripts/31_verify_release_candidate.py` must pass; no deploy without the owner approval packet.

## Credential boundaries
- Never commit `.env`, tokens, cookies or account IDs. `.env.example` documents variables only.
- `PAWDIVIDEND_LIVE_MODE=1` is a safety fuse: it must abort startup and must never be enabled.
- CFLab Analytics stays inert unless the owner registers a Site and sets `PAWDIVIDEND_ANALYTICS_SITE_ID`.
