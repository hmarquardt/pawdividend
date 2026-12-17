# PawDividend Phase 2B — Formal Audit Remediation Register

**Created:** 2026-12-17  
**Baseline Audits:** [phase-2a-independent-audit.md](../reports/phase-2a-independent-audit.md), [public-sandbox-threat-model.md](../reports/public-sandbox-threat-model.md), [deployable-model-review.md](../reports/deployable-model-review.md), [competition-readiness-scorecard.md](../reports/competition-readiness-scorecard.md), [phase-2b-remediation-plan.md](../reports/phase-2b-remediation-plan.md)  
**Pre-Fix Reproduction Evidence:** `artifacts/public/phase2b_before_fix_evidence.json` (`scripts/20_reproduce_phase2a_defects.py`)

The register tracks **32 findings** across the four available independent Phase 2A reports and the associated Phase 2B remediation plan. A fifth standalone audit was not available in the repository or preserved audit checkout. The statuses below reflect local implementation verification and do not convey release authorization.

The detailed reproduction and root-cause text records the Phase 2A baseline. Proposed remedies are the inherited plan where applicable. The Phase 2B verification lines describe the implemented control, measured result and remaining work.

## Phase 2C update (2026-12-17)

Independent Phase 2B-R reverification was accepted; Phase 2C performed local remediation and release engineering. Status changes:

| Finding | After Phase 2C | Evidence |
|---|---|---|
| SEC-06 | **Remediated and verified** | Header middleware now wraps the workspace dispatcher: `tests/test_phase2c_web_standard.py::test_workspace_api_and_shell_carry_hardened_headers`; also adds `Permissions-Policy`, COOP/CORP, HSTS-on-HTTPS and `X-Robots-Tag` |
| NEW-01 | **Resolved** | Same test; CSP and `X-Frame-Options: DENY` present on `/api/*` |
| NEW-02 | **Resolved by claim narrowing (Phase 2D)** | Stale paths corrected. The restricted-data isolated rerun was not produced and cannot be produced here (dataset absent); SCI-01 is closed by removing the strict-isolation claim from every active document and stating the limitation explicitly (see `research/phase-2d-ai-claims-for-judges.md`) |
| NEW-03 | **Resolved** | `requirements-serving.txt` committed at the repository root and consumed by `scripts/30_build_release_artifact.py` and `scripts/33_generate_sbom.py` |
| NEW-04 | **Resolved** | Historical notebook marked SUPERSEDED and wording corrected; `scripts/31_verify_release_candidate.py` fails on `falsif` in active documents |
| NEW-05 | **Partially resolved** | An audited first commit and baseline tag now exist (`scripts/32_git_history_audit.py`); the pre-fix Phase 2A tree is still unrecoverable and no historical claim is fabricated |
| SEC-05 | **Improved, still partial for a public host** | Per-client session cap (default 3), per-client creations/minute, sliding TTL renewal (default 1,800 s) and `Retry-After`; TLS/host validation/container limits remain hosting-gate items (`doc/deployment.md` G5) |
| PUB-01 / PUB-02 | **Improved, still blocked on owner confirmation** | `LICENSE`, `LICENSE-DOCS`, expanded `THIRD_PARTY_NOTICES.md`, SBOM (`artifacts/public/phase2c_sbom.json`), release allowlist and verifier; contributor rights remain an owner decision (`doc/contributor-provenance.md`) |

New Phase 2C engineering deliverables (not audit findings): advisory comparator artifact and model card, integration API (`/api/integration/v1/*`), allocation explanations, sustainability sensitivity model, web-standard compliance matrix (`doc/web-project-standard-compliance.md`), deployment ADR-0002, CI gate, physical-device checklist, Adoption Toolkit.

---

## Summary Index

| ID | Severity | Source Report | Publication-Blocking? | Status |
|---|---|---|---|---|
| `SEC-01` | Critical | Main Audit / Threat Model | Yes (Public Interactive Demo) | Remediated and verified |
| `SEC-02` | High | Threat Model | Yes (Public Demo) | Remediated and verified |
| `SEC-03` | High | Threat Model | Yes (Public Demo) | Remediated and verified |
| `SEC-04` | High | Threat Model | Yes (Public Demo) | Remediated and verified |
| `SEC-05` | High | Threat Model | Yes (Public Demo) | Partially remediated |
| `FIN-01` | Critical | Main Audit | Yes (Public Demo & Live) | Remediated and verified |
| `FIN-02` | High | Main Audit | Yes (Timed Demo & Live) | Remediated and verified |
| `FIN-03` | High | Main Audit | Yes (Public Demo & Live) | Remediated and verified |
| `FIN-04` | High | Main Audit | Yes (Full Settlement Demo & Live) | Remediated and verified |
| `SCI-01` | High | Main Audit | Yes (Strict Isolation Claims) | Partially remediated |
| `ML-01` | High | Main Audit / Model Review | Yes (Probability Claims & Submission) | Remediated and verified |
| `ML-02` | High | Model Review | Yes (Quantitative Claims & Live Routing) | Remediated and verified |
| `PUB-01` | High | Main Audit | Yes (Public Code/Model Release & Submission) | Partially remediated |
| `COMP-01` | High | Scorecard | Yes (Competition Submission) | Partially remediated |
| `COMP-02` | High | Scorecard | Yes (Public Demo & Submission) | Partially remediated |
| `FIN-05` | Medium | Main Audit | Live & Match-Required Claims | Remediated and verified |
| `FIN-06` | Medium | Main Audit | Live & Full Settlement Claims | Partially remediated |
| `SCI-02` | Medium | Main Audit | Submission Claims & Live Efficacy | Remediated and verified |
| `SCI-03` | Medium | Main Audit | Submission Evidence & Live Policy Claims | Partially remediated |
| `UX-01` | Medium | Main Audit | Public 4-Role Demo | Remediated and verified |
| `UX-02` | Medium | Main Audit | Public Usability Gate | Remediated and verified |
| `ECO-01` | Medium | Main Audit | Live Business Case & Cost Claims | Partially remediated |
| `ML-03` | Medium | Model Review | Public Model/Visual Claims & Usability | Remediated and verified |
| `SEC-06` | Medium | Threat Model | Public Deployment Gate | Remediated and verified |
| `SEC-07` | Medium | Threat Model | Public Export Gate | Remediated and verified |
| `SEC-08` | Medium | Threat Model | Public Isolation/Privacy & Future Live | Partially remediated |
| `COMP-03` | Medium | Scorecard | Submission Quality & Live Feasibility | Partially remediated |
| `PUB-02` | Low | Main Audit | Public Publication Clearance | Partially remediated |
| `UX-03` | Low | Main Audit | Release Acceptance Coverage | Accepted limitation requiring owner approval |
| `SEC-09` | Low | Threat Model | Public Deployment Gate | Partially remediated |
| `OPS-01` | Informational | Main Audit | Capacity Claims | Partially remediated |
| `REG-01` | Informational | Main Audit | Live Operation Gate (Locked) | Remediated and verified |

---

## Detailed Finding Records

### `SEC-01` (Critical) — Shared Writeable Sandbox Identity and State
- **Source Report:** Main Audit & Threat Model
- **Reproduction Procedure:** Open two independent `TestClient` sessions (or two independent Chromium contexts) against `create_app()`. Create a synthetic campaign in session A; call `GET /api/bootstrap` in session B without sharing cookies/headers. Observe session A's campaign appears in session B (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Single shared SQLite file in `app.py`, client-supplied `X-Demo-User-Id` header treated as authority, and zero server-issued workspace/session isolation.
- **Affected Workflows & Invariants:** All four participant workflows, concurrency attribution, judging integrity, export scoping, and reset isolation.
- **Proposed Remediation:** Implement `WorkspaceManager` (`src/pawdividend/workspaces.py`) issuing cryptographic `HttpOnly; SameSite=Lax` session cookies (or `X-Sandbox-Session` API token) bound to isolated per-session SQLite WAL databases copied from a deterministic template, with server-side `active_user_id` persona switching (`POST /api/session/persona`).
- **Regression evidence:** tests/test_phase2b_regressions.py — test_sec01_independent_state.
- **Independent Acceptance Criteria:** Two independent browsers/contexts simultaneously execute Sponsor/Rescuer/Donor/Operator mutations without observing each other's campaigns, animals, needs, contributions, receipts, or exports; guessed resource IDs across sessions fail.
- **Remaining Limitations:** Single-process in-memory session registry assumes single-worker Uvicorn unless externalized to Redis/PostgreSQL for multi-instance horizontal scaling.
- **Publication-Blocking Status:** **Blocker** for public interactive demo.
- **Phase 2B verification — Remediated and verified.** A unique server-issued workspace capability dispatches every private API call to its own database. The baseline campaign appeared in a second client. Two current Chromium processes and three contexts completed independently. Independent public-build review pending.


### `SEC-02` (High) — Broad Bootstrap Exposure and Missing Organization Ownership
- **Source Report:** Threat Model
- **Reproduction Procedure:** Inspect `/api/bootstrap` response as an unauthenticated/donor visitor and submit `POST /api/rescuer/animals` as `usr_rescuer_1` targeting `org_us_austin_demo`. Observe global contributions/receipts returned and HTTP `200` cross-org creation (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** `/api/bootstrap` returned global tables unfiltered; `users` lacked `organization_ids_json` ownership and `app.py` did not check org authorization on rescuer writes.
- **Affected Workflows & Invariants:** Donor/sponsor confidentiality, rescuer intake boundaries, operator-only audit visibility.
- **Proposed Remediation:** Add `organization_ids_json` to `users`; enforce `PrivacyService.require_org_access` on animal/need creation and completion; filter `/api/bootstrap` projections by active role and user ID; omit sensitive org evidence notes from non-operator views.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_sec02_rescuer_foreign_org_and_donor_projection.
- **Independent Acceptance Criteria:** Donor bootstrap exposes only public org fields, approved needs, and the caller's own contributions/receipts; rescuer writes to unassigned orgs return HTTP `403`.
- **Remaining Limitations:** Persona switching inside one sandbox lets a judge intentionally inspect other roles within their own isolated demo workspace.
- **Publication-Blocking Status:** **Blocker** for public interactive demo.
- **Phase 2B verification — Remediated and verified.** The rescuer needs a fixture organization assignment. Donors receive eligible needs and own receipt metadata. Operator actions and whole-workspace exports are gated. Fixture personas intentionally share authority to switch within a capability.


### `SEC-03` (High) — Global and Non-Atomic Demo Reset
- **Source Report:** Threat Model
- **Reproduction Procedure:** Create a campaign in session A, call `POST /api/admin/reset-demo` in session B; inspect `app.py` lines 828–845 (`conn.close()` executed outside `lock`). Session A's campaign is wiped (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Single global DB unlinked and recreated while other clients share the connection/path; connection closed outside lock.
- **Affected Workflows & Invariants:** Session availability, SQLite connection integrity under concurrent requests, judge evidence preservation.
- **Proposed Remediation:** Scope `/api/admin/reset-demo` strictly to the caller's own `SandboxWorkspace`; build replacement DB into temp path, close old connection **inside `workspace.lock`**, atomically swap via `os.replace`, reopen WAL connection, and rebind services inside the lock.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_sec03_reset_does_not_erase_other_session.
- **Independent Acceptance Criteria:** Resetting workspace B leaves workspace A's newly created campaigns/donations untouched; concurrent reads/writes against workspace reset do not raise stale-connection errors.
- **Remaining Limitations:** Platform-wide multi-workspace cleanup is triggered internally on TTL expiration rather than by unprivileged HTTP callers.
- **Publication-Blocking Status:** **Blocker** for public interactive demo.
- **Phase 2B verification — Remediated and verified.** A reset requires a valid workspace operator and same-origin write intent. It rejects in-flight workspace operations and is throttled. Context B reset left context A's created campaign intact.


### `SEC-04` (High) — Untrusted Image Reference Reaches Filesystem & Raw Error Propagation
- **Source Report:** Threat Model
- **Reproduction Procedure:** Call `POST /api/rescuer/animals` with `image_filename="../../../artifacts/public/figures/adoption_key_features.png"`. Unmodified server passes path into Pillow and returns HTTP `200` storing traversal string (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Naive path concatenation `(DEMO_IMAGES_DIR / req.image_filename).exists()` without allowlist or `.resolve()` containment; `_handle_domain_error` exposes raw `str(exc)` on `500`.
- **Affected Workflows & Invariants:** Rescuer intake, `IntelligenceService` image loading, error handling.
- **Proposed Remediation:** Enforce exact allowlist `ALLOWED_DEMO_IMAGES` in `demo_images.py` (`resolve_allowed_demo_image`), reject unknown/traversal filenames with HTTP `400`, enforce `Image.MAX_IMAGE_PIXELS` and 2 MB size cap, and sanitize 500 error responses to generic text.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_unrecognized_portrait_is_a_client_validation_error.
- **Independent Acceptance Criteria:** Any `image_filename` not in the 16 allowlisted procedural portrait IDs returns HTTP `400`; internal stack/path strings never appear in HTTP error details.
- **Remaining Limitations:** Custom user image upload remains intentionally disabled in the public sandbox to avoid unmoderated image parser and PII exposure.
- **Publication-Blocking Status:** **Blocker** for public interactive demo.
- **Phase 2B verification — Remediated and verified.** Only bundled filenames reach Pillow, with size and decoded-dimension checks. Unknown portrait requests now return a generic validation error. Internal errors no longer echo source paths.


### `SEC-05` (High) — Missing Abuse Limits, Quotas, Pagination, and Workspace Lifecycle Bounds
- **Source Report:** Threat Model
- **Reproduction Procedure:** Inspect `app.py` for missing body-size limit (`413`), missing rate limit (`429`), unbounded `/api/bootstrap`, and unbounded workspace creation (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Local prototype lacked HTTP body caps, rate limiting, per-workspace entity quotas, pagination limits, TTL expiration, and global workspace count cap.
- **Affected Workflows & Invariants:** Service availability, memory/disk bounds under public judging traffic.
- **Proposed Remediation:** Add 64 KB body-size middleware (`413`), per-session/IP sliding-window rate limiter (`429`), workspace quotas (campaigns/animals/needs/contributions), bounded `/api/bootstrap` & `/api/needs` projections (`limit <= 100`), workspace TTL sweep (default 30 min), and active workspace cap (default 64, returning `503`).
- **Regression evidence:** tests/test_phase2b_regressions.py — test_sec05_request_body_limit, test_workspace_rate_limit_does_not_spill_into_another_session, test_no_session_no_access_cross_session_identifier_expiration_and_capacity.
- **Independent Acceptance Criteria:** Requests over 32 KiB return `413`. Workspace rate and capacity bounds return `429`. Expiry and cleanup remove the workspace database and sidecars.
- **Remaining Limitations:** Reverse-proxy/WAF rate limiting and container memory limits are still needed in any future external deployment environment.
- **Publication-Blocking Status:** **Blocker** for public interactive demo.
- **Phase 2B verification — Partially remediated.** Body limits, TTL cleanup, rate limiting, concurrency bounds, SQLite quotas and the active-session cap are implemented. Sixteen sessions were measured with eight local callers. An anonymous visitor can occupy capacity. Public infrastructure and admission tests remain open.


### `FIN-01` (Critical, raised from Phase 2A High) — Cross-Currency Mixing & Incomplete Reconciliation
- **Source Report:** Main Audit
- **Reproduction Procedure:** Create a USD campaign with `jurisdiction_scope="MY"` and a MYR campaign; contribute 100 minor units from each to `need_01`. `funding_needs.funded_cents` sums USD + MYR (+400) while `reconcile()` reports `invariant_zero_overspend=True` and `invariant_charitable_net_matches_needs=True` (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** `organizations` and `funding_needs` lacked `currency` columns; `ledger_entries` lacked `currency`; `process_contribution` and `expire_and_settle_campaign` did not check currency compatibility; `reconcile()` summed all currencies into one scalar total.
- **Affected Workflows & Invariants:** Campaign creation, contribution settlement, reversion allocation, receipts, exports, operator KPIs, reconciliation.
- **Proposed Remediation:** Add explicit `CHECK (currency IN ('MYR', 'USD'))` columns to `organizations`, `funding_needs`, `match_reservations`, and `ledger_entries`; require explicit ISO `currency` on API requests; prohibit cross-currency contributions and allocations (`CurrencyMismatchError` -> HTTP `409`); rewrite `reconcile()` to compute per-currency, per-organization, and per-campaign invariants AND actively detect DB currency mismatches (`invariant_currency_segregated`).
- **Regression evidence:** tests/test_phase2b_regressions.py — test_fin01_currency_rejected_before_posting, test_reconciliation_detects_equal_opposite_need_errors_and_currency_corruption.
- **Independent Acceptance Criteria:** Cross-currency donation/reversion returns `409` with zero ledger mutation; injected cross-currency records produce a failed overall reconciliation and an explicit posting diagnostic; dashboards/exports never sum MYR and USD minor units.
- **Remaining Limitations:** Multi-currency FX conversion is intentionally prohibited for this prototype; each organization/need operates in one designated ISO currency.
- **Publication-Blocking Status:** **Blocker** for public demo and live operation.
- **Phase 2B verification — Remediated and verified.** The request, campaign and designated need must agree on currency. Mixed-currency mutation is rejected, equal-and-opposite need errors fail reconciliation, and deliberate currency corruption produces diagnostics. Historic records require an explicit reviewed migration for reuse.


### `FIN-02` (High) — Absent Authoritative UTC Expiration Checks & Uncontrolled Early Close
- **Source Report:** Main Audit
- **Reproduction Procedure:** Set `cmp_malaysia_overlooked.expires_at` to yesterday in SQLite; submit a contribution. Modified DB still awards a 100-cent match. Also close an unexpired future campaign silently (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** `process_contribution` checked `status == "active"` without checking `starts_at <= now_utc < expires_at`; `expire_and_settle_campaign` never checked `expires_at` or required an explicit early-close override.
- **Affected Workflows & Invariants:** Match reservations, contribution matching, campaign settlement, clock-driven expiration.
- **Proposed Remediation:** Inject deterministic `clock` into `AccountingLedger` (default `datetime.now(timezone.utc)`); enforce strict half-open window `starts_at <= now_utc < expires_at` inside `BEGIN IMMEDIATE` for reservations, commits, and contributions; reject `expire_and_settle_campaign` before `expires_at` unless `early_close=True` with non-empty `early_close_reason`; add resumable `sweep_expired_campaigns()`.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_fin02_early_close_requires_explicit_reason, test_expiration_boundary_and_pending_authorization_are_resumable.
- **Independent Acceptance Criteria:** Donation at `expires_at - 1s` matches; at exact `expires_at` or `+1s` receives `0` match (or `409` if `require_match=True`); premature close without an explicit recorded reason fails `409`.
- **Remaining Limitations:** The authoritative cutoff is automatic. Grant review is operator-triggered.
- **Publication-Blocking Status:** **Blocker** for timed-expiration demo and live operation.
- **Phase 2B verification — Remediated and verified.** An injected UTC clock verifies a positive match immediately before expiry and a denial at equality. Early closure records a reason. Grant execution remains operator-triggered, so the release can demonstrate cutoff and manual settlement.


### `FIN-03` (High) — Administering Charity Suspension Does Not Propagate to Independent Rescuers
- **Source Report:** Main Audit
- **Reproduction Procedure:** Suspend `org_kl_paws` (administering charity of `org_penang_ind`). Submit a donation to `need_03` (`org_penang_ind`) and run `expire_and_settle_campaign` — both still award matches and reversion grants to `org_penang_ind` (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Eligibility checks inspected only `org.verification_status` without resolving live `administering_charity_id` status inside the transaction.
- **Affected Workflows & Invariants:** Need approval, reservation creation/commit, donor contribution, campaign reversion settlement, organization suspension/reinstatement.
- **Proposed Remediation:** Implement `resolve_and_verify_beneficiary(cur, need_id)` inside `BEGIN IMMEDIATE` across `review_funding_need`, `create_match_reservation`, `commit_match_reservation`, `process_contribution`, and `expire_and_settle_campaign`; snapshot `resolved_administering_charity_id` on contributions, reservations, and ledger entries; hold unallocable reversion funds in `expired_suspended_pending` (`suspended_pending_cents`) if in-scope eligible needs are blocked by suspension rather than silently reallocating or mislabeling settled.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_fin03_partner_suspension_prevents_match, test_suspended_campaign_rechecks_current_route_on_resume.
- **Independent Acceptance Criteria:** Suspending `org_kl_paws` immediately blocks new approvals, reservations, donations, and reversion grants to `org_penang_ind` while preserving prior audit trail; reinstating `org_kl_paws` restores eligibility and permits resolving suspended balances.
- **Remaining Limitations:** Prior settled allocations remain valid and auditable unless explicitly reversed by operator.
- **Publication-Blocking Status:** **Blocker** for public demo and live operation.
- **Phase 2B verification — Remediated and verified.** A partner suspension blocks new obligations and suspends reversion review with the original financial history preserved. Reinstatement permits revalidation and one settlement. Synchronous simulation has no asynchronous processor path.


### `FIN-04` (High) — Post-Close Refund/Reversal Strands Sponsor Pool Balance
- **Source Report:** Main Audit
- **Reproduction Procedure:** Settle a matched contribution on `cmp_malaysia_overlooked`, call `expire_and_settle_campaign`, then call `refund_or_reverse_contribution`. Closed campaign shows `remaining_pool_cents == 100` with `reconciled_exact == True` and re-settlement skips (`already_settled=True`) (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** `refund_or_reverse_contribution` credited `matched_cents` back into a closed campaign's `sponsor_match_pool` without recording a post-close disposition (`returned_to_sponsor_cents` or `post_close_pending_cents`) or updating `reconcile()` to fail on non-zero stranded closed pools.
- **Affected Workflows & Invariants:** Post-close refunds/chargebacks, sponsor statements, `reconcile()` closed-pool disposition invariant.
- **Proposed Remediation:** Add explicit `post_close_policy` (`"return_to_sponsor"` or `"hold_pending_regrant"`), `returned_to_sponsor_cents` / `post_close_pending_cents` columns, `resolve_post_close_balance()`, append-only `sponsor_adjustment` receipt superseding prior statement, and strict `invariant_closed_campaigns_fully_disposed` check in `reconcile()`.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_fin04_refund_after_close_has_sponsor_disposition, test_randomized_minor_units_and_concurrent_refund_race.
- **Independent Acceptance Criteria:** Post-close refund results in `remaining_pool_cents == 0`, either `returned_to_sponsor_cents` credited back or `post_close_pending_cents` explicitly held until resolved via `resolve_post_close_balance()`, linked `sponsor_adjustment` receipt issued, and overall reconciliation succeeds.
- **Remaining Limitations:** In real deployment, `return_to_sponsor` requires a documented sponsor bank/processor refund path or credit memo agreement.
- **Publication-Blocking Status:** **Blocker** for full-settlement demo and live operation.
- **Phase 2B verification — Remediated and verified.** Closed obligations now unwind into an explicit simulated sponsor return and linked sponsor statement adjustment while the donor gets an append-only correction. A terminal campaign must account for every minor unit.


### `SCI-01` (High) — Adoption Preprocessing Used Full Dataset Distribution Before Split
- **Source Report:** Main Audit
- **Reproduction Procedure:** Inspect `src/aifurgood/models_adoption.py::_build_base_features` — rare-breed/state thresholding (`vc >= 15`) and `OneHotEncoder.fit_transform` execute on the combined `dev + holdout` dataframe before fold/holdout indexing (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Tabular categorical encoding was precomputed once on merged `df` instead of inside each training arm.
- **Affected Workflows & Invariants:** Phase 0B `EXP-001`–`EXP-003` methodological strict isolation claims.
- **Proposed Remediation:** Preserve original frozen splits and Phase 0B artifacts untouched; write fold-local `_build_base_features(train_indices=...)` in `src/aifurgood/models_adoption.py` + the restricted-data isolation rerun (not produced; see NEW-02) refitting rare-category thresholds and `OneHotEncoder` strictly on training folds (dev OOF) and dev-only (for holdout), and publish exact side-by-side comparison in the restricted-data isolation rerun artifact (not produced; see NEW-02).
- **Regression evidence:** tests/test_phase2b_science.py.
- **Independent Acceptance Criteria:** Zero validation or holdout row values influence vocabulary/encoder fitting; exact delta vs Phase 0B headline metrics is documented publicly.
- **Remaining Limitations:** Original Phase 0B JSON records remain historical snapshots and are disclosed alongside the strictly isolated rerun rather than overwritten.
- **Publication-Blocking Status:** **Blocker** for strict-isolation submission claims.
- **Phase 2B verification — Partially remediated.** Rare-category thresholds, encoder fitting and embedding-score fallback now derive from the relevant training arm. A synthetic test verifies invariant training features when held-out rows change. No fresh restricted competition comparison cohort or updated headline metric was produced.
- **Phase 2D resolution — narrowed claim (no expanded research).** The restricted PetFinder.my files are not present in this repository, so the isolation rerun cannot be executed locally. The strict-isolation claim is withdrawn: no active document or submission text asserts it; Phase 0B metrics are reported only as historical snapshots with the limitation stated; the deployed comparator uses City of Austin data with its own audited split and never uses competition data. Recording: `research/phase-2d-ai-claims-for-judges.md`.


### `ML-01` (High) — Austin Test Overlap, Early Censoring, and Overclaimed Uncertainty
- **Source Report:** Main Audit & Deployable Model Review
- **Reproduction Procedure:** Join `_construct_episodes` to `train_and_export_open_austin_model()` (`train <= 2022`, `test >= 2023`): observe **814** repeat-animal episodes (710 animals) in test and **451** `<30d` right-censored episodes labeled positive (`not_adopted_30d=1`). Calibrated Brier for cats (`0.2286`) is worse than constant (`0.2267`) (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Temporal split did not exclude training `animal_id`s from test; right-censored episodes `<30d` were assigned negative-adoption labels; single global intercept miscalibrated Cats vs Dogs; runtime returned fabricated `ci_95`.
- **Affected Workflows & Invariants:** Deployable Austin model evaluation, `IntelligenceService`, donor feed cards, reversion priority.
- **Proposed Remediation:** Build `src/pawdividend/open_model_revalidation.py` + `scripts/21_revalidate_austin.py` and `scripts/27_benchmark_advisory_model.py`: exclude `<30d` right-censored episodes from binary evaluation (reporting competing-risks CIF separately), define newly frozen `2024–2025` unseen-animal test cohort (plus `2022` unseen validation/calibration split), compare rules/logistic/smooth-spline/LightGBM, fit species-stratified Platt calibration on `2022` validation only, report cluster-bootstrap paired Brier differences, ship `austin_open_adoption_model_v2.json`, and remove `ci_95` / Malaysian probability claims from `IntelligenceService` & UI.
- **Regression evidence:** scripts/21_revalidate_austin.py and artifacts/public/phase2b_austin_revalidation_v2.json.
- **Independent Acceptance Criteria:** Reproduce the frozen 2021–2022 temporal and unseen-animal tracks, with zero pre-2021 identities in the unseen track and no early-censored episodes in the binary denominator. Inspect the runtime to confirm that it serves welfare rules.
- **Remaining Limitations:** No Malaysian ground-truth prospective validation exists in the sandbox; Austin municipal outcomes still differ structurally from Malaysian shelter/rescue listings.
- **Publication-Blocking Status:** **Blocker** for public probability claims and submission evidence.
- **Phase 2B verification — Remediated and verified.** A revised Austin protocol froze source and cohort hashes, omitted the historical final holdout, separated 21,805 forward episodes from 20,931 unseen-animal episodes, and reported censoring, calibration and uncertainty. The candidate serves no Austin probabilities. External validation remains open.


### `ML-02` (High) — Unvalidated Uncertainty & Age Discontinuities Drive Decisions
- **Source Report:** Deployable Model Review
- **Reproduction Procedure:** Call `IntelligenceService.estimate_adoption_difficulty` at `age_months=36.0` (`0.7151`) vs `36.01` (`0.7801`) — a `0.0650` jump. Also observe `ledger.py` uses `attention_disparity_index` (derived from `adoption_difficulty`) to rank reversion grants (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Step-function age buckets caused boundary cliffs; Fisher matrix + fixed `0.25/0.40` logit cushion produced uncalibrated `ci_95`; `AccountingLedger` used unvalidated Austin/visual scores in default reversion grant allocation.
- **Affected Workflows & Invariants:** `IntelligenceService`, donor sorting, reversion grant allocation.
- **Proposed Remediation:** Replace step buckets with continuous piecewise-linear splines (`log1p(age)` + hinge knots `[3, 12, 36, 84]`), add explicit abstention when species/age missing, remove `ci_95` & confidence labels, and default `AccountingLedger.expire_and_settle_campaign` to `allocation_policy="documented_welfare_only"` so unvalidated Austin scores do not route money unless explicitly tested in research simulation.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_scoring_does_not_infer_probabilities_from_age_thresholds.
- **Independent Acceptance Criteria:** Equivalent intake data on either side of the old age cutoff produces the same operational decision. Missing attributes remain explicit, and reversion uses documented welfare and organization rotation.
- **Remaining Limitations:** Prospective clinical/shelter validation of `documented_welfare_need_score` weights remains future charity-partner field work.
- **Publication-Blocking Status:** **Blocker** for quantitative claims and live fund routing.
- **Phase 2B verification — Remediated and verified.** Per-animal prediction intervals and age cutoffs are absent from runtime funding. The same input around 36 months returns identical welfare and diagnostics. The settlement path uses only documented welfare and organization rotation.


### `PUB-01` (High) — Missing Root License, Notices, and Clean Allowlisted Release Candidate
- **Source Report:** Main Audit
- **Reproduction Procedure:** Inspect repository root for `LICENSE` and `THIRD_PARTY_NOTICES.md` and inspect `pyproject.toml` dependencies (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Only `license = { text = "MIT" }` metadata existed in `pyproject.toml`; no root `LICENSE`, `LICENSE-DOCS`, `THIRD_PARTY_NOTICES.md`, or allowlisted release verifier existed, and serving deps included `torch`/`lightgbm`/`onnxruntime`.
- **Affected Workflows & Invariants:** Public MIT code / CC BY 4.0 doc release, Kaggle winner license compliance, minimal serving build.
- **Proposed Remediation:** Add root `LICENSE` (MIT), `LICENSE-DOCS` (CC BY 4.0), `THIRD_PARTY_NOTICES.md`, separate heavy research/ONNX dependencies into `[project.optional-dependencies]` in `pyproject.toml`, disable optional ONNX by default (`ENABLE_OPTIONAL_ONNX = False`), and add `doc/release-allowlist.md` + `scripts/31_verify_release_candidate.py`.
- **Regression evidence:** scripts/23_stage_sandbox_candidate.py.
- **Independent Acceptance Criteria:** Root license/notice files present; release allowlist excludes `data/`, `artifacts/private/`, `.db`, and optional ONNX; release verifier exits 0.
- **Remaining Limitations:** Final external publication still requires human sign-off on contributor copyright authority and container OS package scan before public hosting.
- **Publication-Blocking Status:** **Blocker** for public release and competition submission.
- **Phase 2B verification — Partially remediated.** A local allowlisted app specimen contains no weights or competition data and starts with 20 pinned runtime packages. A notice inventory exists. Contributor authority, root grants, transitive notices and release clearance remain gates.


### `COMP-01` (High) — Reproducible Competition Notebook Lacks Fitting & Error Analysis
- **Source Report:** Scorecard
- **Reproduction Procedure:** Inspect `notebooks/phase_1_kaggle_reproducible.ipynb` — contains only 2 code cells loading precomputed JSON without training or evaluating any model (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Notebook summarized existing JSON artifacts instead of executing reproducible public-data preprocessing, training, calibration, held-out evaluation, subgroup error analysis, and ledger verification.
- **Affected Workflows & Invariants:** Kaggle Data Science & Modeling judging reproducibility.
- **Proposed Remediation:** Rebuild `notebooks/phase_1_kaggle_reproducible.ipynb` with self-contained Public Domain Austin episode construction, 3-way unseen-animal splits, model training/calibration, subgroup error analysis, synthetic allocation parity check, and sandbox financial invariant verification; execute cleanly end-to-end.
- **Regression evidence:** notebooks/phase_2b_austin_reproducible.ipynb and local nbclient execution.
- **Independent Acceptance Criteria:** Restart-and-run-all succeeds cleanly on public/synthetic data with zero competition IDs and reproduces Phase 2B deployable model and allocation metrics.
- **Remaining Limitations:** On Kaggle itself, the Austin CSVs must be attached as a public Kaggle dataset or fetched from the documented SODA URLs if network is enabled during notebook setup.
- **Publication-Blocking Status:** **Blocker** for competition submission.
- **Phase 2B verification — Partially remediated.** An output-free open Austin candidate executed all six code cells locally, including fit, held-out evaluation and subgroup calibration. Kaggle restart-and-run-all and organizer acceptance of the notebook-to-app connection remain unverified.


### `COMP-02` (High) — Demo Storyboard & Interactive Deployment Readiness Gaps
- **Source Report:** Scorecard
- **Reproduction Procedure:** Compare `reports/demo-storyboard.md` against `app.py` (shared state, manual-only close, UX-01 broken new-animal chooser).
- **Root Cause:** Unremediated P0 security, financial, UX, and model issues invalidated interactive judge claims.
- **Affected Workflows & Invariants:** Interactive judging demo and video walkthrough accuracy.
- **Proposed Remediation:** Remediate P0 issues (`SEC-01`..`06`, `FIN-01`..`06`, `UX-01`..`02`, `ML-01`..`03`), add clock-driven resumable expiration sweep (`sweep_expired_campaigns`) alongside explicit early-close simulation, and update `reports/demo-storyboard.md` to match verified behavior strictly.
- **Regression evidence:** scripts/19_run_playwright_e2e_and_screenshots.py.
- **Independent Acceptance Criteria:** End-to-end 4-role workflow works in isolated browser sessions; storyboard makes zero overclaims; live demo hosting remains blocked pending Phase 2C independent re-review and Kaggle rules confirmation.
- **Remaining Limitations:** Video recording and public hosting URL remain intentionally unexecuted until Phase 2C review gate approval.
- **Publication-Blocking Status:** **Blocker** for public demo and competition submission.
- **Phase 2B verification — Partially remediated.** The revised walkthrough is consistent with verified local four-role activity, isolated contexts and operator-triggered close. Hosted interactive eligibility, release authorization, judging uptime and independent reverification are pending.


### `FIN-05` (Medium) — Idempotency Mismatch Replay & Zero-Match Settlement
- **Source Report:** Main Audit
- **Reproduction Procedure:** Replay `idempotency_key` with changed `donor_amount_cents` (returns original 100-cent contribution); send `require_match=True` filling exact remaining need (settles with `matched_cents == 0`) (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Idempotency lookup did not verify actor or canonical request hash; `room_for_match == 0` did not trigger `MatchUnavailableError` cleanly before settlement; UI generated fresh random key per submit event.
- **Affected Workflows & Invariants:** Retry safety, match guarantee semantics, frontend double-submit protection.
- **Proposed Remediation:** Store `actor_user_id` and canonical `request_hash` on `contributions`, raise `IdempotencyConflictError` (`409`) on mismatch, raise `MatchUnavailableError` (`409`) whenever `require_match=True` and `match_cents <= 0`, and reuse stable checkout `idempotency_key` across retries in `app.js`.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_fin05_retry_payload_conflict, test_currency_scope_strict_inputs_and_no_room_for_match.
- **Independent Acceptance Criteria:** Same key + different amount/need/campaign/actor returns `409`; `require_match=True` with zero room returns `409` leaving balances untouched.
- **Remaining Limitations:** None within sandbox scope.
- **Publication-Blocking Status:** Required for match-required claims and live operation.
- **Phase 2B verification — Remediated and verified.** Identical actor and payload replay the original, changed intent yields 409, a required zero match fails, and the browser keeps one token across an unresolved retry.


### `FIN-06` (Medium) — Pending vs Terminal States, Shared-Shelter Region, and Unfunded Campaigns
- **Source Report:** Main Audit
- **Reproduction Procedure:** Call `expire_and_settle_campaign(..., grant_authorized=False)` -> sets `status="expired_settled"`. Inspect `need_18` (`shared_shelter`) -> assigned `state_region="ALL"` (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Unconditional `status = 'expired_settled'` update regardless of `retention_reason`; `need_row["animal_state"] or "ALL"` bypassed geographic scope checks for shared shelter needs.
- **Affected Workflows & Invariants:** Operator authorization pending state, regional scope restrictions, unfunded campaign cancellation.
- **Proposed Remediation:** Transition `grant_authorized=False` to non-terminal `expired_pending_authorization` (resumable), resolve shared-shelter region from `organizations.state_region` (never `"ALL"`), reject settling unfunded `draft_committed` campaigns (provide `cancel_unfunded_campaign`), and separate simulated gateway events from future processor/bank disbursement proof.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_expiration_boundary_and_pending_authorization_are_resumable.
- **Independent Acceptance Criteria:** `grant_authorized=False` leaves pool resumable; shared needs obey org state eligibility; unfunded drafts cannot be settled as funded pools.
- **Remaining Limitations:** Real processor/bank disbursement verification remains a Phase 2 live gate item.
- **Publication-Blocking Status:** Required for full settlement fidelity claims and live operation.
- **Phase 2B verification — Partially remediated.** Authorization and beneficiary suspension statuses are explicit and resumable. Shared needs use organization region. The sandbox has synchronous donation attempts and no async payment authorization, provider settlement, disbursement or bank evidence.


### `SCI-02` (Medium) — Causal Evidence Misstated as Donor-Targeting "Falsification"
- **Source Report:** Main Audit
- **Reproduction Procedure:** Inspect `EXP-008` / `research/hypothesis-register.md` / `app.py` / `demo-storyboard.md` claiming donor-targeting ML was "falsified".
- **Root Cause:** `EXP-008` on `n=10,017` Karlan & List holdout (`~2.07%` response, MDE `$0.627/solicitation`) was underpowered for heterogeneous treatment effects (`+$37.09/1k`, SE `188.71`, Holm `p=1.0`). Lack of statistical power is non-demonstration of improvement, not equivalence or proof of zero effect.
- **Affected Workflows & Invariants:** Scientific claims in `hypothesis-register.md`, `app.py`, `demo-storyboard.md`, and submission writeup.
- **Proposed Remediation:** Replace "falsified" wording everywhere with accurate statistical statement while retaining the product decision to exclude donor-level ML match targeting.
- **Regression evidence:** research/phase-2b-claims-and-economics.md and artifacts/public/causal_fundraising.json.
- **Independent Acceptance Criteria:** Zero "falsif*" claims remain in active product/research docs; paired interval, power/MDE, and 2005 US direct-mail context are disclosed accurately.
- **Remaining Limitations:** Online Malaysian donor response elasticity remains unmeasured until an approved charity trial.
- **Publication-Blocking Status:** Required for competition submission claims.
- **Phase 2B verification — Remediated and verified.** Current claims describe low power and unproven heterogeneous improvement, preserve the decision against donor targeting, and give the paired estimate, interval and historical setting.


### `SCI-03` (Medium) — Allocation Simulator Correlation, Unequal-Budget Framing, and Ledger Divergence
- **Source Report:** Main Audit
- **Reproduction Procedure:** Inspect `src/pawdividend/allocation_research.py` vs `src/pawdividend/ledger.py`: generator draws `visual` negatively correlated with `diff`; donor-drop regimes change budget for hybrid only; ledger used `0.08` org penalty while simulator used `0.06` (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** Two separate allocation implementations existed; simulator coupled unequal-budget demand stress with equal-budget policy comparisons.
- **Affected Workflows & Invariants:** Allocation research charts, operator campaign settlement, policy trade-off claims.
- **Proposed Remediation:** Unify allocation routine into `allocate_reversion_grants` called by BOTH `AccountingLedger` and `simulate_policy_allocation`; add `independent_visual_shuffled` regime; evaluate multi-seed (`42..46`), equal-budget vs demand-stress separately, and report partial vs fully funded counts and org concentration.
- **Regression evidence:** scripts/22_verify_phase2b_resources.py and test_welfare_simulation_and_real_sandbox_ledger_post_same_awards.
- **Independent Acceptance Criteria:** Given identical eligible inputs and policy parameters, `AccountingLedger` and `allocation_research` produce bit-for-bit identical grant allocations; `artifacts/public/phase2b_resources_and_economics.json` (synthetic_allocation) separates equal-budget from unequal-budget stress.
- **Remaining Limitations:** Real donor conversion differences between popularity-sorted vs welfare-sorted feeds remain unmeasured.
- **Publication-Blocking Status:** Required for submission evidence and live policy claims.
- **Phase 2B verification — Partially remediated.** Canonical cent allocation now drives both welfare-policy simulation and ledger. Three seeds and three correlation regimes distinguish equal-budget comparisons from hypothetical stress. A fixed cohort reproduced the same need IDs and awards in the allocator and posted ledger. Wider parity regimes and actual care service impacts remain unverified.


### `UX-01` (Medium) — Newly Created Rescuer Animal Unavailable in Funding Need Form
- **Source Report:** Main Audit
- **Reproduction Procedure:** Create a new animal in Rescuer Intake tab; inspect `#need-animal` select options — newly created animal is absent (`scripts/20_reproduce_phase2a_defects.py`).
- **Root Cause:** `app.js` populated `#need-animal` by iterating `state.bootstrap.needs` (existing needs) instead of an animals list (`state.bootstrap.animals`).
- **Affected Workflows & Invariants:** End-to-end 4-role Rescuer -> Operator -> Donor journey.
- **Proposed Remediation:** Return workspace-scoped `animals` in `/api/bootstrap` and `/api/rescuer/animals`; populate `#need-animal` from `state.bootstrap.animals` filtered to `#need-org`; auto-select newly created animal after creation.
- **Regression evidence:** scripts/19_run_playwright_e2e_and_screenshots.py.
- **Independent Acceptance Criteria:** Newly created animal immediately appears in `#need-animal`, submits a need, passes Operator approval, and appears in Donor browse feed without manual DB edits.
- **Remaining Limitations:** None in sandbox workflow.
- **Publication-Blocking Status:** **Blocker** for public four-role demonstration.
- **Phase 2B verification — Remediated and verified.** The newly created animal is preselected for the funding need. Both desktop and mobile complete intake, approval, checkout and reconciliation from this path. Reload preserves server data.


### `UX-02` (Medium) — First Donor Checkout Lacks Major-Unit Currency Clarity, Match Preview & Role Guidance
- **Source Report:** Main Audit
- **Reproduction Procedure:** Open Donor tab as default MYR user (`usr_donor_1`); minor-unit field (`5000`), mixed currency default pool (`cmp_us_demo_no_reversion` / `cmp_malaysia_overlooked`), no match preview, and manual separate role switching across tabs.
- **Root Cause:** Frontend exposed raw minor units, did not auto-match pool currency to selected need currency, lacked pre-commit match preview, and lacked tab-level role prompts.
- **Affected Workflows & Invariants:** First-time judge/donor usability, currency clarity, sponsor/rescuer/operator onboarding.
- **Proposed Remediation:** Display and accept currency-aware major units (`RM 50.00` / `$50.00`), filter/auto-select matching-currency pool, add live pre-commit Gift & Match Preview card, reuse stable checkout `idempotency_key`, and add inline one-click role-switch banners on Sponsor/Rescuer/Operator tabs.
- **Regression evidence:** scripts/19_run_playwright_e2e_and_screenshots.py.
- **Independent Acceptance Criteria:** First-time user completes full 4-role flow on desktop and mobile using ordinary major-unit amounts, clear currency badges, and visible match/receipt disclosures.
- **Remaining Limitations:** Physical mobile hardware and screen-reader panel testing remain open release checks (`UX-03`).
- **Publication-Blocking Status:** Required for public usability gate.
- **Phase 2B verification — Remediated and verified.** Checkout uses major units, explicit currency, compatible campaign selection, match preview and positive-match confirmation. Tabs select their fictional roles and reconcile server state. Unmoderated first-time studies are pending.


### `ECO-01` (Medium) — Unvalidated Standalone Hosting Assumptions & Subsidy Gap
- **Source Report:** Main Audit
- **Reproduction Procedure:** Inspect `src/pawdividend/economics.py` (`compute_usd = 0.85`, expected 1k-MAU cost `$130.29` vs `$18.00` separate 5% allowance -> `$112.29` shortfall).
- **Root Cause:** Compute cost used an unpriced scaling formula (`$0.85`) below realistic public IPv4 VPS/Lightsail-class baselines (`~$5–7/mo` + backups/monitoring) and omitted an explicit integrated-charity-operator comparison.
- **Affected Workflows & Invariants:** Economics projections in `economics.py`, `/api/research/allocation-compare`, writeup/video cost claims.
- **Proposed Remediation:** Update `economics.py` with explicit **Standalone Operator** (realistic `$7/mo` baseline VPS + backups/monitoring at 1k MAU) vs **Integrated Charity Operator** budgets, benchmark the minimal ONNX-disabled runtime (`phase2b_benchmarks_and_economics.json`), and clearly label hypothetical donor/sponsor inputs vs observed local measurements.
- **Regression evidence:** scripts/22_verify_phase2b_resources.py and research/phase-2b-claims-and-economics.md.
- **Independent Acceptance Criteria:** Economic outputs distinguish observed latency/RAM/disk from estimated hosting/labor and hypothetical gift volume, showing realistic break-even requirements.
- **Remaining Limitations:** Actual sponsor demand, conversion rate, and partner labor hours remain unvalidated empirically.
- **Publication-Blocking Status:** Required for competition cost claims and live business case.
- **Phase 2B verification — Partially remediated.** Standalone and integrated examples explicitly model subsidy gaps. Neither donor conversion, sponsor demand, partner marginal staffing nor payer commitment has been validated.


### `ML-03` (Medium) — Input Discrepancies, Implicit Mix/Stray Defaults & Image Aspect Distortion
- **Source Report:** Deployable Model Review
- **Reproduction Procedure:** Inspect `app.js` (hardcoded `is_mixed_breed: true, is_stray_intake: true`, `#anm-age` max `240` vs API `300`), `intelligence.py` (`unknown` mix treated identically to `False`), and direct `resize((224, 224))` vs Torchvision V2 center-crop.
- **Root Cause:** Frontend omitted breed/intake-origin controls; model lacked 3-level unknown indicators; optional ONNX path stretched rectangular images.
- **Affected Workflows & Invariants:** Rescuer animal intake form, `IntelligenceService` scoring and explanations.
- **Proposed Remediation:** Add explicit `Mixed / Pure / Unknown` and `Stray / Non-Stray / Unknown` UI & API controls, train v2 model with explicit unknown indicators, align age max (`300`), tie explanations strictly to actual inputs/coefficients, use Torchvision V2 resize+center-crop if ONNX is ever enabled, and label photo output strictly as technical image quality.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_scoring_does_not_infer_probabilities_from_age_thresholds.
- **Independent Acceptance Criteria:** `None` vs `False` follow distinct coefficient paths; UI supports explicit unknown selections; explanations match actual model terms.
- **Remaining Limitations:** User-uploaded arbitrary photos remain disabled in public sandbox (`SEC-04`).
- **Publication-Blocking Status:** Required for public model/visual claims and usability.
- **Phase 2B verification — Remediated and verified.** Unknown intake attributes remain unknown and portrait diagnostics check file quality. The runtime no longer uses ONNX aspect scaling or claims predictive appeal. Photo usefulness and cross-site intake parity are future research.


### `SEC-06` (Medium) — Missing CSRF Policy, CSP, and Hardened Response Headers
- **Source Report:** Threat Model
- **Reproduction Procedure:** Inspect `app.py` HTTP responses — no `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Cache-Control: no-store`, or cookie-CSRF token validation.
- **Root Cause:** Prototype used custom header only and omitted defensive HTTP response headers.
- **Affected Workflows & Invariants:** Browser session security once cookie-backed isolation is introduced.
- **Proposed Remediation:** Enforce double-submit `pawdividend_csrf` cookie + `X-CSRF-Token` validation and `Origin` check on all cookie-authenticated mutating endpoints; add restrictive CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, and `Cache-Control: no-store` on `/api/*`.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_no_session_no_access_cross_session_identifier_expiration_and_capacity, scripts/19_run_playwright_e2e_and_screenshots.py.
- **Independent Acceptance Criteria:** Cookie-backed `POST` without valid `X-CSRF-Token` returns `403`; all responses include hardened security headers.
- **Remaining Limitations:** HTTPS `Secure` cookie flag must be enabled behind TLS termination in any public deployment.
- **Publication-Blocking Status:** **Blocker** for public deployment.
- **Phase 2B verification — Remediated and verified.** Browser same-origin write intent, HttpOnly scoped cookies, cache control and CSP are in the local candidate. An external TLS, proxy and Secure-cookie policy needs release review.


### `SEC-07` (Medium) — Spreadsheet Formula Injection & Internal Diagnostics in Exports/Errors
- **Source Report:** Threat Model
- **Reproduction Procedure:** Inspect `receipts.py::export_ledger_csv` (writes raw unescaped `note`/`tx_ref` strings) and `app.py::_handle_domain_error` (forwards `str(exc)` on `500`).
- **Root Cause:** RFC-4180 CSV writer did not neutralize leading `=`, `+`, `-`, `@`, `\t`, `\r`; error handler returned raw 500 strings.
- **Affected Workflows & Invariants:** Operator CSV/JSON exports, API error responses.
- **Proposed Remediation:** Neutralize spreadsheet formula prefixes in `export_ledger_csv()`, scope exports to caller's isolated workspace, include explicit currency column, and return generic `"Internal server error"` on unexpected `500`s.
- **Regression evidence:** tests/test_phase2b_regressions.py — test_unrecognized_portrait_is_a_client_validation_error, test_no_session_no_access_cross_session_identifier_expiration_and_capacity.
- **Independent Acceptance Criteria:** Notes starting with `=cmd|...`, `+1`, `-1`, `@SUM` are prefixed cleanly in CSV output; 500 responses leak no tracebacks/paths.
- **Remaining Limitations:** None in sandbox export scope.
- **Publication-Blocking Status:** Required for public export gate.
- **Phase 2B verification — Remediated and verified.** CSV cell sanitization and explicit currency columns are implemented. API errors return bounded validation or generic internal messages. Whole-workspace exports require the fictional operator behind a valid capability.


### `SEC-08` (Medium) — Privacy Claims Exceeded Prototype Controls (Static Key & Incomplete Export)
- **Source Report:** Threat Model
- **Reproduction Procedure:** Inspect `privacy.py` line 42 (hardcoded deterministic Fernet seed), `app.py::privacy_export` (omits animals and needs created by user), and `doc/privacy-and-data-retention.md` (claims anonymization while retaining linkable rows).
- **Root Cause:** Deterministic key simplified stateless restarts; privacy export queried only `users`, `contributions`, and `receipts`.
- **Affected Workflows & Invariants:** Privacy encryption, `/api/privacy/export`, `/api/privacy/erase`, privacy documentation accuracy.
- **Proposed Remediation:** Generate fresh ephemeral `Fernet.generate_key()` per isolated workspace (`workspaces.py` & `PrivacyService`); include `animals_created` and `needs_created` (`created_by_user_id`) in `/api/privacy/export`; accurately document that prototype erasure is pseudonymization (`ERASED_USER_...`) preserving immutable ledger rows on fictional fixtures only.
- **Regression evidence:** tests/test_phase1_sandbox.py::test_privacy_encryption_prohibited_pii_and_erasure_and_reset.
- **Independent Acceptance Criteria:** Two workspaces cannot decrypt each other's encrypted contact payloads; `/api/privacy/export` returns animals and needs created by the user.
- **Remaining Limitations:** Managed KMS rotation and real PII retention workflows remain mandatory Phase 2 live prerequisites.
- **Publication-Blocking Status:** Required for public isolation/privacy gate and future live gate.
- **Phase 2B verification — Partially remediated.** The deterministic key was removed, export includes authored submissions, and short-lived scoped workspaces clear related state. Free text may still contain real information and profile removal preserves linkable history until cleanup.


### `COMP-03` (Medium) — Storyboard & Submission Narrative Exceeds Validated Evidence
- **Source Report:** Scorecard
- **Reproduction Procedure:** Compare `reports/demo-storyboard.md` narration against Phase 2A audit findings (claims automated clock expiration, "falsified" donor targeting, unvalidated US$1.26 hosting sufficiency).
- **Root Cause:** Draft storyboard reflected pre-audit framing.
- **Affected Workflows & Invariants:** Writeup & Video rubric alignment.
- **Proposed Remediation:** Update `reports/demo-storyboard.md`, `research/phase-2b-claims-and-economics.md`, and `research/competition-compliance-checklist.md` to match verified Phase 2B implementation, realistic standalone vs integrated budgets, and exact evidence labels.
- **Regression evidence:** reports/demo-storyboard.md and research/phase-2b-claims-and-economics.md.
- **Independent Acceptance Criteria:** Zero contradiction between storyboard/writeup claims and Phase 2B test/benchmark evidence.
- **Remaining Limitations:** Final 3-minute video remains unrecorded pending Phase 2C approval.
- **Publication-Blocking Status:** Required for submission quality and live feasibility.
- **Phase 2B verification — Partially remediated.** The storyboard and claims register account for consent, simulated money, external validity and subsidy. A final timed video, submission write-up and official acceptance remain outstanding.


### `PUB-02` (Low) — Release Screening Limits & Notebook Output Scrubbing
- **Source Report:** Main Audit
- **Reproduction Procedure:** Check candidate file inventory, embedded notebook outputs, and asset hashes (`scripts/31_verify_release_candidate.py`).
- **Root Cause:** Full allowlisted release verification script and scrubbed/cleanly re-executed notebook were not formalized.
- **Affected Workflows & Invariants:** Public release packaging and provenance verification.
- **Proposed Remediation:** Add `doc/release-allowlist.md` and `scripts/31_verify_release_candidate.py` verifying allowlisted files, zero competition ID leaks across all code/docs/notebooks, and exact SHA-256 matches on all 16 procedural portraits.
- **Regression evidence:** scripts/23_stage_sandbox_candidate.py and tests/test_phase1_sandbox.py::test_phase1_src_and_artifacts_have_no_competition_leaks.
- **Independent Acceptance Criteria:** Release verifier passes cleanly on the allowlist with zero competition data, zero private models, and verified portrait hashes.
- **Remaining Limitations:** Final human review of any newly created screenshots/video before upload remains mandatory.
- **Publication-Blocking Status:** Required for public publication clearance.
- **Phase 2B verification — Partially remediated.** The new notebook has zero stored code outputs. The allowlist excludes old notebooks, data and fitted models from the runtime. Full provenance and history-aware review of the exact public candidate remain open.


### `UX-03` (Low) — Physical Device & Assistive Technology Coverage
- **Source Report:** Main Audit
- **Reproduction Procedure:** Run Playwright Chromium mobile (`390×844`) and desktop (`1280×800`) journeys with keyboard tab traversal and tap-target checks.
- **Root Cause:** Headless Chromium emulation does not exercise physical mobile touch/viewport behavior or screen-reader announcements.
- **Affected Workflows & Invariants:** Accessibility and responsive mobile usability.
- **Proposed Remediation:** Maintain accessible ARIA tablist/live-regions/labels/44px targets and expand multi-context Playwright desktop + mobile coverage (including reloads, errors, empty states, duplicate clicks). Document physical device and screen-reader testing as remaining release acceptance coverage.
- **Regression evidence:** scripts/19_run_playwright_e2e_and_screenshots.py.
- **Independent Acceptance Criteria:** Automated desktop + mobile journeys pass with zero console/page errors, zero horizontal overflow, >=44px tap targets, and keyboard navigation.
- **Remaining Limitations:** Physical device and screen-reader (VoiceOver/NVDA) testing requires human manual verification prior to public release.
- **Publication-Blocking Status:** Release acceptance coverage (non-automated limitation disclosed).
- **Phase 2B verification — Accepted limitation requiring owner approval.** Desktop and mobile Chromium emulation, keyboard tab changes and 44px touch targets passed. Physical mobile, screen reader and first-time user panel evidence remain pending. Any waiver requires the owner and independent reviewer.


### `SEC-09` (Low) — Shared Research/App Dependency Footprint & Base-Image Audit Scope
- **Source Report:** Threat Model
- **Reproduction Procedure:** Inspect `pyproject.toml` — serving dependencies included `torch`, `torchvision`, `lightgbm`, `onnx`, `onnxruntime`, `duckdb`, `polars`, `jupyterlab`.
- **Root Cause:** Single combined dependency list used for both research pipeline and web server.
- **Affected Workflows & Invariants:** Runtime attack surface, container size, transitive license review.
- **Proposed Remediation:** Separate `[project].dependencies` in `pyproject.toml` to the minimal serving stack (`cryptography`, `fastapi`, `numpy`, `pillow`, `python-multipart`, `uvicorn`) and place research/ONNX tools in `[project.optional-dependencies]`. Document SBOM / base-OS scan requirement in `reports/public-sandbox-threat-model.md`.
- **Regression evidence:** scripts/23_stage_sandbox_candidate.py.
- **Independent Acceptance Criteria:** Minimal serving dependency list contains zero heavy ML/torch packages; no known advisories in pinned lock at review time.
- **Remaining Limitations:** Final deployed Linux container OS-library scan and SBOM generation apply only when a public host image is built.
- **Publication-Blocking Status:** Public deployment gate.
- **Phase 2B verification — Partially remediated.** The staged serving-only environment contains 20 packages and excludes training/ONNX libraries. Final Linux build, SBOM, transitive notices and reachable advisory scan remain pending.


### `OPS-01` (Informational) — Local Resource Measurements vs Minimal Public Build
- **Source Report:** Main Audit
- **Reproduction Procedure:** Run `economics.py` benchmark — previous run included local ONNX file and bypassed HTTP/session isolation overhead.
- **Root Cause:** Benchmark measured direct Python calls with optional ONNX present rather than minimal ONNX-disabled isolated workspace build.
- **Affected Workflows & Invariants:** Capacity and memory claims.
- **Proposed Remediation:** Re-run benchmarks with `ENABLE_OPTIONAL_ONNX = False` measuring minimal cold/warm inference, isolated workspace creation overhead, per-workspace disk size, 8-thread WAL throughput, and peak RSS (`artifacts/public/phase2b_resources_and_economics.json`).
- **Regression evidence:** scripts/22_verify_phase2b_resources.py.
- **Independent Acceptance Criteria:** Reported resource metrics explicitly match the minimal ONNX-disabled serving configuration.
- **Remaining Limitations:** Single-host local measurements do not substitute for load testing on the actual public cloud target.
- **Publication-Blocking Status:** Required before public capacity claims.
- **Phase 2B verification — Partially remediated.** Measured 16 local workspaces, 200 direct ledger transactions, wall time, RSS, bootstrap bytes and database disk. Network-facing public capacity, cold start on the final image, backup and restore remain unmeasured.


### `REG-01` (Informational) — Simulation & Regulatory Safety Gates Held
- **Source Report:** Main Audit
- **Reproduction Procedure:** Attempt `PAWDIVIDEND_LIVE_MODE=1`, `SimulatedPaymentAdapter(mode="live")`, `enable_official_tax_receipts=True`, and check seeded `official_tax_receipts_enabled == 0`.
- **Root Cause:** N/A — control verified working as designed.
- **Affected Workflows & Invariants:** Regulatory lock, tax receipt prevention, live adapter rejection.
- **Proposed Remediation:** Preserve all existing hard locks (`LIVE_FUNDRAISING_ENABLED = False`) and clearly separate software-provider vs charity-operator responsibilities in `doc/regulatory-compliance.md` and `doc/financial-responsibility-matrix.md`.
- **Regression evidence:** tests/test_phase1_sandbox.py.
- **Independent Acceptance Criteria:** All live flags/adapters/tax-receipt toggles remain strictly rejected.
- **Remaining Limitations:** Statutory charity registration, processor contracts, and tax template approval remain mandatory Phase 2 live gates (`doc/live-operation-approval-checklist.md`).
- **Publication-Blocking Status:** Held (Live operation remains locked).
- **Phase 2B verification — Remediated and verified.** The simulation lock held before and after changes. SQLite independently constrains official and deductible receipt flags to zero. Donor receipts exclude the sponsor's match from personal gifts. Future finance decisions require a separate live gate.

