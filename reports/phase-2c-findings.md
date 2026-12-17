# PawDividend Phase 2C findings — local release engineering and product strengthening

**December 17, 2026 · implementation phase (not an audit).** Scope was set by the accepted Phase 2B-R review and then re-focused by the owner direction: PawDividend is an open-source hackathon deliverable under Elastic Banana, not a commercial fundraising service. Public deployment, competition submission and live financial activity remain blocked.

## 1. Results at a glance

| Check | Result |
|---|---|
| Repository test suite (`python -m pytest -q`) | **93 passed** (46 Phase 2B + 47 new Phase 2C) |
| Phase 2B-R adversarial harness re-run (`scripts/24_phase2br_independent_review.py`) | **63 / 63** — the single Phase 2B-R failure (NEW-01 headers) now passes |
| Independent browser harness re-run (`scripts/25_phase2br_independent_browser.py`) | **17 / 17**, zero console/page errors |
| Elastic Banana web-standard validator (`check-build --browser`) | **0 errors, 0 warnings** on the built `dist/` |
| Release candidate verifier (`scripts/31_verify_release_candidate.py`) | **0 errors** — 49 runtime files hash-verified, 206 restricted identifiers sampled, 0 leaks |
| Git history audit (`scripts/32_git_history_audit.py`) | **passed**, 0 findings, 251 files, `data/` and `artifacts/private/` ignored |
| Advisory comparator benchmark | Forward AUROC **0.7372** / Brier 0.2042; unseen **0.7372** / 0.2050; p50 0.038 ms |

## 2. Workstream 1 — Repository foundation

- The local repository had **no commits, no remote, no history** at the start of Phase 2C. Rather than fabricate history, I created one accurately dated first commit (`fda336f`, tagged `phase-2c-local-baseline`) after an automated audit of every stageable file, followed by one small commit recording the first-push manifest.
- `scripts/32_git_history_audit.py` checks tracked/stageable paths for `data/`, `artifacts/private/`, forbidden suffixes (`.db`, `.onnx`, `.parquet`, `.npy`, …), and secret patterns; confirms `data/`, `artifacts/private/`, `.venv/` and `dist/` are git-ignored. Result: 0 findings over 251 files.
- `artifacts/public/phase2c_first_push_manifest.json` lists every file with SHA-256 and states `push_authorized: false`. **No remote was configured and nothing was pushed.** The owner reports that `hmarquardt/pawdividend` has been created remotely; visibility must be verified by the owner before any push.
- All research evidence is preserved; the superseded Phase 1 notebook is kept and clearly marked rather than deleted.

## 3. Workstream 2 — Licensing and reproducibility

- Added `LICENSE` (MIT, code) and `LICENSE-DOCS` (CC BY 4.0, documentation) with explicit exclusions for competition data, restricted weights, third-party datasets and Elastic Banana internal material.
- Rewrote `THIRD_PARTY_NOTICES.md` (runtime packages, datasets, models, assets, internal material, SBOM pointer).
- `doc/contributor-provenance.md` records what the repository can prove and the **seven owner confirmations** still required (copyright holder name, rights over allowlist files, licence split, competition exclusions, brand use, research publication). **These are blocking for publication and are not resolved by code.**
- `artifacts/public/phase2c_sbom.json`: CycloneDX-shaped SBOM with 20 pinned serving packages, licences from installed metadata, and SHA-256 of every runtime file. OS-package scan is explicitly recorded as NOT RUN (needs the hosting image).
- `requirements-serving.txt` is now committed at the repository root, resolving NEW-03.
- Broken references repaired (NEW-02): stale script/artifact paths in the register were reconciled; the restricted-data adoption isolation rerun is recorded as **not produced** rather than implied.
- Stale terminology removed (NEW-04): the historical notebook is marked SUPERSEDED and no active document contains the old "falsification" claim; the verifier fails if that wording returns.

## 4. Workstream 3 — Remaining audit findings

| Finding | Result |
|---|---|
| **NEW-01 (headers)** | **Fixed.** The workspace dispatcher is registered before the header middleware, so `/api/*` responses now carry CSP, `X-Frame-Options: DENY`, `Permissions-Policy`, COOP/CORP, `X-Robots-Tag`, HSTS on HTTPS. Regression: `test_workspace_api_and_shell_carry_hardened_headers`. |
| **SEC-06** | Now **remediated and verified** (was downgraded to partial in Phase 2B-R for exactly this gap). |
| **NEW-02** | Referenced paths reconciled; one genuine evidence gap (restricted-data isolation rerun) is documented instead of implied. |
| **NEW-03** | Resolved by committing `requirements-serving.txt`. |
| **NEW-04** | Resolved; guarded by the verifier and a test. |
| **NEW-05** | Partially resolved: an audited baseline commit and tag now exist; the pre-fix Phase 2A tree is still unrecoverable and no historical claim is manufactured. |
| **SEC-05 (anonymous capacity)** | **Improved:** per-client session cap (default 3), per-client workspace creation limit (6/min), sliding TTL renewal (1,800 s), `Retry-After` on every 429, optional `X-Forwarded-For` trust only when enabled. Admission now needs a new browser profile rather than a single scripted loop to exhaust the 24-workspace cap. Network-level rate limiting, TLS/`Secure` cookies, host validation and container limits remain **hosting-gate** items. |
| **SEC-08** | Privacy document now states that persona export is workspace-scoped, not per-person; analytics privacy behaviour documented. |
| **PUB-01/PUB-02/SEC-09** | Improved locally (licences, notices, SBOM, allowlist, verifier, leak scan); still blocked on owner confirmations and a hosting image. |
| **OPS-01/ECO-01** | Local measurements and a concise illustrative cost model refreshed; no vendor quote or payer exists. |
| **UX-03** | Not waived. `doc/physical-device-acceptance-checklist.md` prepared for the owner to run (Android Chrome, macOS Safari, VoiceOver/TalkBack, keyboard-only, new-user comprehension, receipt download, all four workflows). |

## 5. Workstream 4 — Deployed AI component (advisory comparator)

**Decision: integrate the revised Austin model as a clearly labelled advisory comparator; keep welfare ranking on documented rules.**

- Verified the exact model, feature set (9 numeric terms, no names/IDs/care fields), label (no recorded adoption within 30 days, competing exits inside the negative label), cohorts (fit 105,901 pre-2020; calibration 8,288 in 2020; evaluation 2021–22 read-only) and licensing (City of Austin public domain; **no PetFinder weights**).
- `scripts/26_train_advisory_adoption_model.py` refits with the frozen protocol hyperparameters, asserts the 2021–22 and 2023–25 cohorts are never used for fitting, exports a 267 KB JSON tree ensemble, and proves a pure-Python scorer equals LightGBM (max |Δ| = 1.3e-15 on 2,500 rows).
- `scripts/27_benchmark_advisory_model.py` scores the **shipped artifact** with the deployed scorer: forward 0.7372/0.2042, unseen 0.7372/0.2050 — identical to the independently reproduced research numbers; p50 0.038 ms, p95 0.047 ms.
- Runtime: `pawdividend.advisory`, no LightGBM/ONNX/Torch import; rewrites no ledger or eligibility logic; abstains when species or age is missing; falls back to the rules message when the artifact is absent; exposes `not_for` and `funding_coupling: none`; a test asserts reconciliation before and after the advisory endpoint is unchanged.
- Model card: `doc/advisory-model-card.md`. Evidence: `artifacts/public/phase2c_advisory_model_benchmark.json`.
- **Honest limit:** this is still one US municipal shelter. It is presented as a comparator, never as a Malaysian adoption probability, and it does not drive money.

## 6. Workstream 5 — Fundraising viability (proportionate, per owner direction)

`pawdividend.sustainability` + `scripts/28_economics_sensitivity.py` produce a 108-row illustrative grid (3 scenarios × 3 allowance rates × 4 sponsor counts × 3 charity counts) plus break-even arithmetic: expected standalone gap USD 119.03 after a 5% allowance, equal to ~33% allowance, three USD-50 sponsors or three USD-40 charities. Kept deliberately small and clearly hypothetical; documented in `research/phase-2c-fundraising-economics.md` for **prospective operators**, not as a business plan for Elastic Banana.

## 7. Workstream 6 — Elastic Banana engineering standard

Read the canonical `skills/web-project-standard/SKILL.md`, `release-checklist.json`, `skills/publish-where-it-belongs/SKILL.md` and `publishing-registry.json` from the local `~/elasticbanana` checkout (only read; nothing modified, no Site registered, no registry change). Implemented WPS-01…WPS-28; matrix at `doc/web-project-standard-compliance.md`. Highlights: percent-encoded inline SVG favicon, 1200×630 social card + icons generated deterministically, full OG/X/canonical metadata, robots/sitemap/`/version.json`, branded 404, skip link and footer landmarks, clamp typography and 44 px targets, first-party cookieless CFLab client that is inert locally and on 404. Proposed registry entry: `research/publishing-registry-entry.proposed.json`.

## 8. Workstream 7 — Deployment architecture

`doc/adr-0002-hosting-and-runtime-architecture.md` compares (A) FastAPI + SQLite WAL on one small host, (B) Cloudflare Workers + D1/Durable Objects, (C) browser-only simulation. **Chosen: A**, because B would require rewriting the ledger and would lose the SQLite constraints that enforce the receipt locks, and C would move authority into the page. Scaling notes are documented for future adopters rather than implemented. `doc/release-allowlist.md`, `artifacts/public/phase2c_runtime_release_manifest.json` (49 runtime files) and `.github/workflows/ci.yml` (validate on every push; deploy job disabled and fails closed) define the gate. Nothing was provisioned, no DNS touched, no Cloudflare resource created.

## 9. Workstream 8 — Competition verification

Owner-supplied statements dated 2026-12-17 are recorded in `research/phase-2c-competition-verification.md`: the **Data description explicitly permits sandbox or simulated payments**, and the **Rules limit each team to one submission**. The third-party tracker's "5 submissions per day" is explicitly superseded and must not be used. Remaining uncertainties: hosted-URL vs runnable-notebook, whether a rules engine plus advisory comparator satisfies the ML expectation, special awards, winner IP obligations. The primary text has **not** been saved locally yet; the owner is asked to export Rules and Data into the repository.

## 10. Product additions under the revised direction

- **Integration surface** so other organizations can reuse the engine without the reference app: `/api/integration/v1/manifest` (capabilities, invariants, licence, endpoint index) and `/api/integration/v1/match-quote` (pure, no-write match quote with reasons), plus `doc/integration-guide.md`. `AccountingLedger.quote_match` is tested to equal the settled match.
- **Understandable allocation explanations:** every reversion grant now carries an `explanation` string stating the welfare score, the rotation penalty, and why the amount was capped by the remaining need or the pool.
- **State:** unchanged — simulation only; no payments; no official receipts.

## 11. Adoption Toolkit (deliverable started after core acceptance)

`doc/adoption-toolkit/`: overview, marketing playbook, sponsor pitch sheet, illustrative operating-economics guide, launch-readiness checklist, campaign starter kit, plus a combined printable HTML sheet and a locally generated PDF. Explicitly advisory, CC BY 4.0, "not legal, tax, accounting or regulatory advice", and "not validated". No application functionality was added for it (a test asserts no toolkit routes exist).

## 12. Open findings and blockers after Phase 2C

| Item | Status | Blocking |
|---|---|---|
| Owner confirmation of contributor rights, copyright holder and licence split | Open — `doc/contributor-provenance.md` | Public repo / publication |
| Real device, screen reader and first-time-user acceptance (UX-03) | Open — checklist prepared | Public demo |
| Hosting gate: TLS, `Secure` cookies, host validation, container limits, proxy rate limits, OS scan | Not started (no infrastructure authorized) | Public deployment |
| CFLab Site registration | Not registered (owner action, WPS-23) | Live analytics |
| Authoritative Kaggle Rules/Data/Evaluation text saved locally | Partly (owner summary only) | Submission |
| SCI-01 restricted-data isolation rerun | Not produced | Submission evidence claim |
| Kaggle notebook restart-and-run, write-up, ≤3-min video | Not done | Submission |
| Live financial operation | Locked by design | Everything live |

See [phase-2c-release-approval-packet.md](phase-2c-release-approval-packet.md) for the decision request.
