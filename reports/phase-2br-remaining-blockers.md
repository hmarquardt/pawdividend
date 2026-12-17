# PawDividend Phase 2B-R remaining blockers

**December 17, 2026 · Independent Phase 2B-R review.** Every finding that is not fully remediated after independent reverification, with severity, reproducible evidence, remediation still required and release-blocking status. Evidence references are to `scripts/24_phase2br_independent_review.py`, `scripts/25_phase2br_independent_browser.py`, `artifacts/public/phase2br_independent_api_evidence.json`, `artifacts/public/phase2br_independent_browser_evidence.json` and the repository suite.

**Disposition counts:** 17 remediated and verified · 14 partially remediated · 1 accepted limitation requiring owner approval · 5 new findings raised by this review · 0 unresolved with no reproduction path.

## 1. Summary

| ID | Severity | Status after review | Public sandbox | Submission | Live operation |
|---|---|---|---|---|---|
| SEC-05 | High | Partially remediated | **Blocker** | — | Blocker |
| SEC-06 | Medium | Partially remediated (downgraded) | **Blocker** (low effort) | — | — |
| SEC-08 | Medium | Partially remediated | Blocker | — | Blocker |
| SEC-09 | Low | Partially remediated | Blocker | Blocker | Blocker |
| FIN-06 | Medium | Partially remediated | — | — | **Blocker** |
| SCI-01 | High | Partially remediated | — | **Blocker** | — |
| SCI-03 | Medium | Partially remediated | — | Blocker | Blocker |
| ECO-01 | Medium | Partially remediated | — | Blocker | **Blocker** |
| OPS-01 | Informational | Partially remediated | Blocker | — | Blocker |
| PUB-01 | High | Partially remediated | **Blocker** | **Blocker** | Blocker |
| PUB-02 | Low | Partially remediated | Blocker | Blocker | — |
| COMP-01 | High | Partially remediated | — | **Blocker** | — |
| COMP-02 | High | Partially remediated | **Blocker** | **Blocker** | — |
| COMP-03 | Medium | Partially remediated | — | **Blocker** | — |
| UX-03 | Low | Accepted limitation, owner approval required | Owner decision | Owner decision | — |
| NEW-01 | Low | New — header gap | Blocker (fix first) | — | — |
| NEW-02 | Low | New — traceability | — | Blocker | — |
| NEW-03 | Info | New — manifest provenance | — | — | — |
| NEW-04 | Low | New — stale claim | — | Blocker (hygiene) | — |
| NEW-05 | Info | New — no diffable baseline | — | Blocker (process) | — |

---

## 2. Partially remediated findings

### SEC-05 (High) — Abuse limits, admission and worker capacity

- **Verified.** 32 KiB body cap (`413`), per-workspace 180 requests/minute (`429`), eight in-flight requests, per-table quotas (35 creations then `429`; 40 organizations), session cap, TTL cleanup removing database files, reset cooldown and in-flight refusal, operator-only reset. Sixteen workspaces with eight threads all reconciled; with `max_sessions=24` and 16 already open, only eight more anonymous workspaces opened.
- **Reproducible evidence.** `SEC-05.*`, `SEC-03.f`, `CONC-01…05`.
- **Why partial.** Capacity is first-come and anonymous: `CONC-03` opened eight workspaces unauthenticated until `429`, so a visitor can deny judging capacity for an hour (default TTL 3,600 s, 24 sessions, ≤24 openings per 60 s). The session registry is in-process: a restart or a second worker orphans workspaces. No reverse-proxy or WAF limit, no `Secure` cookie enforcement, no host validation, no container memory/CPU bound, no crash cleanup, no capacity test on the target host.
- **Remediation required.** Admission control or keyed entry for new workspaces; shorter TTL with idle eviction; externalised session store or a documented single-worker deployment with restart semantics; TLS with `secure_cookie=True`, host validation, proxy limits; container limits; a load test on the final image at the intended judging profile.
- **Blocking.** **Public sandbox: yes.** Live: yes (subset).

### SEC-06 (Medium, downgraded by this review) — CSRF and hardened response headers

- **Verified.** Same-origin plus demo-intent enforcement and `Sec-Fetch-Site` rejection (`403`); `HttpOnly`, `SameSite=Strict`, `Path=/api` cookie; CSP with `frame-ancestors 'none'` and `X-Frame-Options: DENY` on `/`, static assets and `/api/health`; `Cache-Control: no-store`, `nosniff`, `Referrer-Policy: no-referrer` on `/api/*`.
- **Reproducible evidence.** `SEC-06.c` **fails**: `api_x_frame_options: null`, `api_content_security_policy: null` on `GET /api/bootstrap`, `401`, `403`, `404` and session responses.
- **Why partial.** The register's acceptance criterion requires hardened headers on *all* responses. The `SandboxWorkspaces` dispatcher is registered with `add_middleware` and short-circuits `/api/*` outside the header middleware.
- **Remediation required.** Add both headers in the dispatcher's `secured_send` or wrap the dispatcher inside the header middleware; then correct the SEC-06 wording. No exploit demonstrated: JSON responses with `nosniff` and `no-store`, no HTML rendered from API data.
- **Blocking.** **Public sandbox: yes** (fix before hosting). Not a financial or isolation control.

### SEC-08 (Medium) — Privacy claims versus controls

- **Verified.** Deterministic Fernet seed removed; two `PrivacyService` instances cannot decrypt each other's payloads; `/api/privacy/export` returns authored animals and needs; erasure anonymises and blocks further actions; API bypasses the service worker.
- **Reproducible evidence.** `SEC-08.a…d`.
- **Why partial.** Free text can still contain real information and only pattern checks guard it. Because personas share a workspace, any capability holder can read another persona's export or statement (`SEC-08.b` returned `usr_donor_2` for that header) — deliberate and documented, but privacy export is *workspace*-scoped, not *user*-scoped. Encryption is process-local, not per workspace. Erasure retains linkable ledger and submission text until cleanup; a crash can leave temporary files.
- **Remediation required.** Public sandbox: state in the UI and privacy document that privacy export is per workspace, not per person. Live: managed KMS with rotation, per-subject access control, retention and deletion SLAs, incident response.
- **Blocking.** Public sandbox: wording change before hosting. Live: blocker.

### SCI-01 (High) — Adoption preprocessing used the full distribution

- **Verified.** `_build_base_features` takes `train_indices`; my re-run of `test_phase2b_science.py` and its invariant check confirm held-out category values cannot change training-arm features.
- **Why partial.** No fresh comparison cohort from the restricted competition data was produced, so no updated headline metric exists; `scripts/21_revalidate_adoption_isolation.py` and `artifacts/public/phase2b_adoption_isolation_revalidation.json` referenced by the register do not exist (NEW-02). The original Phase 0B numbers remain historical snapshots with disclosed method.
- **Remediation required.** Publish the side-by-side isolated revalidation with a frozen cohort and delta against the Phase 0B headline, or state plainly in the notebook and write-up that historical competition metrics predate the fix and are not quoted as current.
- **Blocking.** **Submission: yes.** Not public-sandbox blocking; the runtime serves no competition model.

### SCI-03 (Medium) — Simulator and ledger divergence

- **Verified.** Both paths call `allocate_reversion_grants`; a fixed cohort produced identical need IDs and cent amounts in allocator and posted ledger; three seeds and three correlation regimes separate equal-budget comparison from demand stress; partial versus fully funded counts and organization concentration are reported.
- **Why partial.** Parity is shown on one fixture cohort; `artifacts/public/phase2b_allocation_revalidation.json` cited by the register does not exist (the data is in `phase2b_resources_and_economics.json`, NEW-02). Donor conversion differences between welfare-sorted and popularity-sorted feeds remain unmeasured.
- **Remediation required.** Widen the parity fixture set and record it; label simulated charts as conditional on generator assumptions in the write-up.
- **Blocking.** Submission: yes (evidence). Live: yes (policy claims).


### FIN-06 (Medium) — Pending versus terminal states, shared-shelter region, unfunded campaigns

- **Verified.** `grant_authorized=False` leaves `expired_pending_authorization` with no sponsor statement and a passing reconciliation; a later authorized call settles once; a repeated close returns `already_settled`; no-consent campaigns retain the pool; an unfunded `draft_committed` closes as `closed` rather than settling; `need_18` resolves to `Selangor` instead of `ALL`.
- **Reproducible evidence.** `FIN-06.a…d`.
- **Why partial.** The state machine is synchronous. There is no authorized-but-unsettled payment state, no capture, no disbursement, no provider settlement event, no chargeback, no bank reconciliation feed. "Pending authorization" refers to the operator's grant decision, not a payment.
- **Remediation required.** Before any live pilot: asynchronous authorization and capture states with idempotent provider events, disbursement records with bank references, chargeback handling, and a reconciliation feed from processor and bank.
- **Blocking.** **Live: yes.** Not a public-sandbox blocker; the sandbox states the limitation accurately in `doc/campaign-beneficiary-transitions.md`.

### ECO-01 (Medium) — Hosting economics and the subsidy gap

- **Verified.** `phase2b_resources_and_economics.json` carries standalone and charity-integrated budgets per scenario. Expected 1,000-MAU: standalone USD 137.03, integrated USD 84.97, illustrative allowance USD 18.00, gaps USD 119.03 and USD 66.97; conservative and favourable scenarios bracket them (gaps USD 247.23/134.51 and 57.15/30.66). My independent measurements reproduce the local figures within noise.
- **Why partial.** Every revenue input is hypothetical (25 gifts/month at USD 24, USD 360 sponsor match). No vendor quote, no partner confirming marginal staffing, no processor agreement, no payer, no measured public traffic.
- **Remediation required.** Obtain a hosting quote for the real target, a processor quote with the actual fee schedule and a written partner estimate of incremental hours; re-run the model and publish realised-versus-estimated after any pilot.
- **Blocking.** **Live: yes.** Submission: yes for any viability claim.

### OPS-01 (Informational) — Local measurements versus a public build

- **Verified.** Independently measured cold 44.82 ms, session 33.47 ms, bootstrap 54.42 ms, gift 20.39 ms, 21,040 bootstrap bytes, 3,961,856 database bytes across 16 workspaces, 84.22 MB peak RSS; the artifact's 200-transaction ledger figure is 0.055 s on one process.
- **Why partial.** Single-process, single-host, in-process ASGI; network listener, TLS termination, container image, cold image start, backup/restore, sustained disk growth and multi-worker behaviour are unmeasured.
- **Remediation required.** Repeat on the chosen host and image at the expected judging profile, including cold start and restore.
- **Blocking.** Public sandbox: yes (capacity claims). Live: yes.

### PUB-01 (High) — Root licence, notices and a clean release candidate

- **Verified.** Staging reproduces 43 files and 20 pinned packages with zero hash drift; the specimen contains no competition data, no restricted weights and no secrets; `THIRD_PARTY_NOTICES.md` exists and is honest about what is pending.
- **Why partial.** There is **no `LICENSE`**, no `LICENSE-DOCS`, no contributor grant, no licence texts for the pinned packages, no SBOM, no OS-package scan and no completed final artifact inventory. `pyproject.toml` asserts MIT while no licence file exists. Portrait provenance needs an author identity and a grant. `doc/release-allowlist.md`, `scripts/24_verify_release_candidate.py` and `scripts/22_revalidate_deployable_model.py` referenced by plan/register do not exist (NEW-02).
- **Remediation required.** Owner-confirmed contributor rights; root code and documentation grants; verified third-party licence texts; signed asset register; the allowlist document and verifier; OS scan and SBOM for the chosen image; review of history, generated media and attachments.
- **Blocking.** **Public sandbox: yes. Submission: yes.** Live: yes.

### PUB-02 (Low) — Release screening limits and notebook scrubbing

- **Verified.** The Austin notebook stores zero outputs; the allowlist excludes old notebooks, raw data, private models and ONNX; my scan of 240 restricted identifiers and description prefixes found zero hits in public material; all 16 portraits match registered hashes.
- **Why partial.** No machine-enforced verifier runs on the exact final candidate; provenance of short paraphrases and transformed media cannot be established by token search; history-aware review of a committed repository (which does not exist) is outstanding.
- **Remediation required.** Commit the candidate, run an allowlist verifier in CI, and human-review every image and notebook output in the final package.
- **Blocking.** Public sandbox: yes (clearance). Submission: yes.


### COMP-01 (High) — Reproducible competition notebook

- **Verified.** `notebooks/phase_2b_austin_reproducible.ipynb` has six code cells, zero outputs, no competition identifiers, source-file SHA-256 pins and a full fit/calibrate/evaluate/error-analysis flow; its protocol matches the independently re-run `scripts/21_revalidate_austin.py`.
- **Why partial.** It has never run on Kaggle (restart-and-run-all), the Austin CSVs must be attached or fetched there, and the linkage between the notebook's modeling and the app's rules engine is not established for judges. `scripts/21_revalidate_adoption_isolation.py` and other referenced artifacts are missing (NEW-02).
- **Remediation required.** Execute restart-and-run-all in a clean Kaggle environment, publish dataset provenance, and add a short section stating exactly what the app deploys and why the rules engine is not the notebook model.
- **Blocking.** **Submission: yes.**

### COMP-02 (High) — Demo storyboard and interactive deployment readiness

- **Verified.** The storyboard matches verified behaviour; local isolation, the four-role journey, reasoned early close and reconciliation all hold; no overclaim of automated expiration or live payment remains.
- **Why partial.** No hosted URL, no recorded walkthrough, no organizer confirmation that a simulation-only interactive system qualifies, and no acceptance of this independent review yet.
- **Remediation required.** Obtain the organizer ruling and release authorization, host at an approved location behind TLS with SEC-05 complete, record the video against the hosted build, update the storyboard if hosting changes any step.
- **Blocking.** **Public sandbox: yes. Submission: yes.**

### COMP-03 (Medium) — Submission narrative versus evidence

- **Verified.** The narrative is consistent with the Phase 2B evidence and claims register; economics and causal claims are correctly classified.
- **Why partial.** No write-up and no timed video exist; `doc/economics-and-scientific-claims-register.md` referenced by the register does not exist (the register is `research/phase-2b-claims-and-economics.md`, NEW-02).
- **Remediation required.** Produce the write-up (≤1,500 words per the announcement) and ≤3-minute video from the hosted build, and check every number against `research/phase-2b-claims-and-economics.md`.
- **Blocking.** Submission: yes.

---

## 3. Accepted limitation requiring owner approval

**UX-03 (Low) — physical device and assistive-technology coverage.** Automated evidence passes (44 px targets, no horizontal overflow at first paint or after a full journey, ARIA tablist with arrow-key traversal, named controls, live regions, zero console/page errors). Not covered: real touch and virtual-keyboard behaviour, iOS Safari/PWA install, VoiceOver/NVDA announcement order, first-time-user comprehension. Consequences of accepting are in [the reverification report](phase-2br-independent-reverification.md#8-the-single-limitation-requiring-owner-approval): residual device and accessibility risk stays with the owner, no WCAG conformance may be claimed, and the exposure is a lost usability rating rather than money or personal data. A waiver must be written, scoped, dated and re-opened if the interface changes. **Blocking:** owner decision required before any public link; no code change required.


---

## 4. New findings from this review

**NEW-01 (Low) — CSP and X-Frame-Options absent on workspace API responses.** Reproduce: `GET /api/bootstrap` (or any `/api/*` workspace response) and inspect headers — `cache-control: no-store`, `x-content-type-options: nosniff`, `referrer-policy: no-referrer`, but `content-security-policy` and `x-frame-options` are `null`; `/` and `/api/health` carry both. Cause: the dispatcher registered with `add_middleware` sits outside the header middleware. Remediation: add the headers in `secured_send` or reorder the middleware, then correct the SEC-06 claim. **Blocking:** public sandbox (low effort, must fix before hosting); no demonstrated exploit.

**NEW-02 (Low, traceability) — eight referenced paths do not exist.** `scripts/21_revalidate_adoption_isolation.py`, `scripts/22_revalidate_deployable_model.py`, `scripts/24_verify_release_candidate.py`, `doc/release-allowlist.md`, `doc/economics-and-scientific-claims-register.md`, `artifacts/public/phase2b_adoption_isolation_revalidation.json`, `artifacts/public/phase2b_allocation_revalidation.json`, `artifacts/public/phase2b_benchmarks_and_economics.json`; `config.AUSTIN_OPEN_MODEL_V2_PATH` also points to a missing file. Reproduce: `test -e` each path. Remediation: reconcile register references with real paths, or supply the missing evidence and allowlist. **Blocking:** submission (evidence trail and artifact inventory); not a runtime defect.

**NEW-03 (Info) — `requirements-serving.txt` provenance.** It appears in `phase2b_serving_manifest.json` but is generated by the staging script and absent from the tree. Reproduce: `scripts/23_stage_sandbox_candidate.py <dir>` and compare. Remediation: record the staging command as provenance or version the file. **Blocking:** none.

**NEW-04 (Low, claims hygiene) — one stale wording remains.** `notebooks/phase_1_kaggle_reproducible.ipynb` markdown still says "EXP-008 ML donor targeting falsification". The notebook is excluded from the allowlist and labelled historical; no other active document uses `falsif*`. Remediation: correct or delete the phrase, or mark the notebook superseded in its first cell. **Blocking:** submission hygiene.

**NEW-05 (Info, verification) — no diffable baseline.** `git log` shows no commits on `main`; no preserved Phase 2A tree exists, so the "eleven regression cases failed against the baseline" claim cannot be re-checked and the plan's "versioned, diffable candidate" requirement is unmet. Remediation: commit the candidate and archive the adjudicated baseline with a diff. **Blocking:** submission process; not a product defect.

---

## 5. Observations that are not defects

- **Persona access inside a workspace** is intentional: any capability holder can act as any seeded persona, including the operator and other personas' privacy exports and statements. It is documented in the threat model, privacy document and register. It limits what "privacy export" means for a public demo and must not be described as per-person access control.
- **`Secure` cookie off on loopback** is correct locally and a required change behind TLS (`secure_cookie=True`).
- **Held-balance scalar** (`suspended_pending_cents`) has no posting-lineage check but is netted against the campaign pool. My adversarial probe could not create spendable funds (`RECON-02`: 4,900 granted of 5,000 with 100 matched) and a terminal mismatch is detected (`RECON-01`). Worth a clarifying comment in `reconciliation.py`; not a finding.
- **Reset clears the audit log** with the rest of the workspace, as documented for a disposable workspace; acceptable only because the workspace is synthetic and short-lived.
- **Competition archives and private weights** remain outside the tree and the allowlist; `artifacts/private/` and `data/` are gitignored.


---

## 6. Documentation inventory and the authoritative sections still missing

**Present and read.** Four Phase 2A reports; remediation plan; remediation findings; reverification plan; revised Austin evaluation; protocol revision 2; audit register; claims register; regulatory compliance; financial invariants; currency accounting; campaign and beneficiary transitions; receipt and reporting specification; privacy and retention; live operation checklist; responsibility matrix; product definition; ADR; model and asset licence registers; external data register; hypothesis register; competition compliance checklist; storyboard; `THIRD_PARTY_NOTICES.md`; serving manifest; cohort freeze and revalidation artifacts; local resource and economics evidence.

**Missing — authoritative competition sections.** Kaggle **Overview** (description, prizes, submission summary), **Data** (dataset terms for both original challenges and any new data), **Evaluation** (rubric text, weights, rating definitions), **Judges**, **Rules** (competition-specific and general: eligibility, jurisdictions, entrant types, team and entry requirements, public attachments, demo obligations, IP and winner obligations, addenda), **Tracks & Awards** (categories, special awards, obligations) and **Submission Requirements** (which artifacts, whether the notebook must be public and runnable, whether a hosted demo URL is mandatory, deadlines and timezone). The organizer announcement transcription supplies dates, deliverables and judging categories but not the controlling terms, and a third-party tracker independently lists the prize, dates, team size, daily submission cap and that judging is by PetFinder.my and Kaggle reviewers, while marking eligibility "unconfirmed".

**Missing — project documents referenced by the register.** `doc/release-allowlist.md`; `doc/economics-and-scientific-claims-register.md`; the three missing scripts and three missing artifacts in NEW-02; a committed `requirements-serving.txt` (NEW-03); a preserved Phase 2A baseline (NEW-05); `LICENSE` and `LICENSE-DOCS` (PUB-01).

---

## 7. Blocking summary by gate

**Public sandbox blockers.** SEC-05 (admission control, TLS, host validation, container limits, restart semantics, public load test); SEC-09/PUB-01/PUB-02 (root licence grant, contributor rights, third-party licence texts, SBOM/OS scan, final inventory); COMP-02 (organizer ruling on a simulation-only demo); UX-03 owner waiver; NEW-01 headers. Verified as *not* blocking: every currency, expiry, beneficiary, session-isolation, receipt and reconciliation control.

**Competition submission blockers.** COMP-01 (Kaggle run, notebook-to-app linkage); COMP-02/COMP-03 (hosted demo, write-up, timed video, public links); PUB-01 publication rights; SCI-01 fresh isolated benchmark; NEW-02 traceability; NEW-04/NEW-05 hygiene and diffable baseline; plus the unreadable authoritative Kaggle sections and the unresolved eligibility question.

**Future live-operation blockers.** The entire [live operation checklist](../doc/live-operation-approval-checklist.md) plus FIN-06 (no asynchronous payment, disbursement or bank path), ECO-01 (no quote, payer or partner), SEC-08 (KMS, retention, deletion), SEC-09/PUB-01 (image and supply chain), and all regulatory approvals: charitable solicitation and registration, tax receipt authority and templates, processor and money-transmission analysis, corporate sponsorship and commercial co-venturer questions, sanctions and AML, PDPA/CCPA data protection, and signed sponsor, partner and charity agreements. **No real payment, official tax receipt or live fundraising path exists or is authorized.**

