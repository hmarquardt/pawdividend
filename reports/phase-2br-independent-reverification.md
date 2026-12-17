# PawDividend Phase 2B-R independent reverification

**Review date** 2026-12-17. **Reviewer role** Independent reviewer, separate from the Phase 2B implementation and from the Phase 2A audit. **Candidate** the single local working tree at `~/aifurgood` with no VCS commits (`git log` reports no commits on `main`), Python 3.12.13, pytest 9.2.0, macOS arm64, headless Chromium via Playwright.

**Gate outcome** The local synthetic candidate withstands independent adversarial scrutiny on every Critical and High financial and isolation finding previously claimed remediated. One residual control gap (NEW-01, response headers), one claims-hygiene item (NEW-04) and three traceability gaps (NEW-02, NEW-03, NEW-05) are recorded. Public hosting, competition submission and live financial operation remain **blocked**. This report stops at the release recommendation gate; the recommendation is in [phase-2c-release-recommendation.md](phase-2c-release-recommendation.md).

No production code, test, serving-manifest artifact or original dataset was modified during this review. Two reviewer scripts were added (`scripts/24_phase2br_independent_review.py`, `scripts/25_phase2br_independent_browser.py`) and two aggregate evidence files were written (`artifacts/public/phase2br_independent_api_evidence.json`, `artifacts/public/phase2br_independent_browser_evidence.json`). They are review evidence and are **not** part of the proposed release allowlist.

---

## 1. What I read, and how the claims were tested

Reviewed: the four independent Phase 2A reports ([main audit](phase-2a-independent-audit.md), [threat model](public-sandbox-threat-model.md), [model review](deployable-model-review.md), [scorecard](competition-readiness-scorecard.md)), the [remediation plan](phase-2b-remediation-plan.md), [remediation findings](phase-2b-remediation-findings.md), [reverification plan](phase-2b-reverification-plan.md), [revised Austin evaluation](phase-2b-deployable-model-evaluation.md), the [audit remediation register](../doc/audit-remediation-register.md), the finance and regulatory documents, the [competition compliance checklist](../research/competition-compliance-checklist.md), the claims register, protocol, licence registers and `THIRD_PARTY_NOTICES.md`.

Confirmed by the task's clarification: the "five audit deliverables" are **four review reports plus one remediation plan**. No separate fifth independent audit report exists in the tree or in any preserved checkout, and the register states the same. I did not reconcile against a fifth report.

Implementation read line by line for the invariants under test: `app.py`, `sandbox.py`, `ledger.py`, `reconciliation.py`, `receipts.py`, `eligibility.py`, `charity_admin.py`, `privacy.py`, `intelligence.py`, `payment_adapter.py`, `db.py`, `config.py`, `allocation_research.py`, `static/app.js`, `static/index.html`.

**Verification principle applied.** The repository suite was run once for the record, but every conclusion below rests on newly written adversarial scenarios, independent re-execution of research code and direct inspection of the code paths that implement each invariant.

### 1.1 Commands run and actual results

| Activity | Command | Result |
|---|---|---|
| Repository suite | `.venv/bin/python -m pytest -v -p no:cacheprovider` | **46 passed in 35.81 s** (re-run after the review evidence files were added: 46 passed in 38.09 s) |
| Independent API/adversarial harness | `.venv/bin/python scripts/24_phase2br_independent_review.py` | **62 of 63 checks passed**; the only failure is new finding NEW-01 |
| Independent browser journeys | `.venv/bin/python scripts/25_phase2br_independent_browser.py` | **17 of 17 checks passed**; zero console or page errors |
| Austin revalidation re-run | frozen script run against read-only sources, output redirected to `/tmp` | **cohort fingerprints identical; every AUROC, Brier and count in the revised report reproduced** |
| Release staging | `.venv/bin/python scripts/23_stage_sandbox_candidate.py /tmp/staged_review` | **43 files, 20 packages, zero hash differences** against the published serving manifest |
| Independent resource measurement | reviewer script, isolated SQLite workspaces | cold 44.82 ms, session 33.47 ms, bootstrap 54.42 ms, gift 20.39 ms, 21,040 bootstrap bytes, 3,961,856 DB bytes, 84.22 MB peak RSS |

### 1.2 Limitations of this review, stated up front

- **No baseline tree exists.** The reverification plan asks for baseline and candidate runs from separate local trees, and the findings report claims eleven regression cases failed against a preserved Phase 2A checkout. The repository has no commits, no preserved baseline and no diff, so I could not reproduce the pre-fix failures; only `artifacts/public/phase2b_before_fix_evidence.json` records them. See NEW-05.
- **No physical device, screen reader or first-time-user panel** was used; browser evidence is headless Chromium emulation, as in Phase 2A.
- **No hosted, TLS, reverse-proxy or container build** was examined, because none exists.
- **The controlling Kaggle text could not be read** (Section 10), so rubric and eligibility conclusions rest on the organizer announcement as transcribed in the repository plus an independent third-party tracker.

---

## 2. Disposition of the 32 register findings

The register records 18 remediated, 13 partially remediated and 1 accepted limitation. My dispositions agree on 31 and differ on one: `SEC-06` is **partially remediated**, not fully verified, because two headers named in its own acceptance criterion are absent on every workspace API response (NEW-01).

| Disposition | Count | Findings |
|---|---:|---|
| Remediated and independently verified | 17 | SEC-01, SEC-02, SEC-03, SEC-04, FIN-01, FIN-02, FIN-03, FIN-04, FIN-05, ML-01, ML-02, ML-03, SCI-02, UX-01, UX-02, SEC-07, REG-01 |
| Partially remediated | 14 | SEC-05, SEC-06 (downgraded by this review), SCI-01, SCI-03, FIN-06, COMP-01, COMP-02, COMP-03, PUB-01, PUB-02, SEC-08, SEC-09, ECO-01, OPS-01 |
| Accepted limitation requiring owner approval | 1 | UX-03 |
| Unresolved | 0 | — |
| Not reproducible | 0 | — |

Details for the partial items, the accepted limitation and the new findings are in [phase-2br-remaining-blockers.md](phase-2br-remaining-blockers.md).

### 2.1 Per-finding evidence for the 17 findings verified as remediated

| Finding | Independent check that established the disposition |
|---|---|
| SEC-01 | `SEC-01.a…e`: campaign invisible in workspace B, cross-workspace identifier refused, reset of B preserves A, separate database files, operator-only and throttled reset, reset refused while a write is in flight |
| SEC-02 | `SEC-02.a…c`, `SEC-04`: rescuer animal and need writes to unassigned organizations `403`; donor projection limited to seven organization fields and the caller's own contributions; pending need hidden from donors; operator retains audit detail |
| SEC-03 | `SEC-01.c…e`, `SEC-03.f`: scoped atomic reset prepared before swap, operator gate, 15-second cooldown, `409` during an in-flight write, browser-level confirmation that a second context's reset left the first campaign intact |
| SEC-04 | `SEC-04.a…b`: traversal and non-image filenames `400`; valid portrait `200`; no path or traceback in any response; injected unexpected exception yields the fixed `500` message |
| FIN-01 | `FIN-01.a…e` and the corruption/equal-and-opposite probes: three-way currency agreement, zero postings on rejection, per-currency reconciliation with no scalar total, corruption detected |
| FIN-02 | `FIN-02.a…f`: database-forwarded expiry, exact equality boundary at ±1 µs, future `starts_at` refused, reasoned early close, replay inert |
| FIN-03 | `FIN-03.a…e`, `FIN-06.d`: dependent approvals and gifts blocked on suspension, historic routes preserved, reinstatement restores eligibility, shared-shelter region from the organization |
| FIN-04 | `FIN-04.a…c`: post-close refund moves the match to `returned_to_sponsor_cents`, remaining pool zero, `reconciled_exact`, linked sponsor adjustment and donor correction, duplicate reversal refused, closure replay inert |
| FIN-05 | `FIN-05.a…b`, `CONC-04`: actor-bound and payload-bound idempotency, changed payload `409`, different actor separate, zero-room required match refused with no row written, eight concurrent retries produce one gift |
| ML-01 | Section 6: independent re-run of the frozen protocol reproduced cohorts and metrics; runtime serves no probability or interval |
| ML-02 | `SCI/ML-01`: identical output either side of the former 36-month cutoff, no `adoption_difficulty` or `ci_95`; settlement uses documented welfare only |
| ML-03 | `BROWSER-mobile.e`, `SCI/ML-01`: explicit unknown intake values, portrait diagnostics return quality measures only, no predictive or aspect-distorting ONNX path in serving (`SCI/ML-02`) |
| SCI-02 | Register and claims text reviewed: no `falsif*` claim in product, storyboard or claims register; paired estimate, SE, power limit and historical setting present; one stale phrase remains in the superseded notebook (NEW-04) |
| UX-01 | `BROWSER-mobile.e…g`, `BROWSER-mobile.f`: newly created animal preselected for the need, approval and donor visibility, state survives reload |
| UX-02 | `BROWSER-mobile.b`, `BROWSER-mobile.i`: major-unit entry, currency badge, compatible campaign selection, live match preview, separated receipt lines, no overflow on mobile |
| SEC-07 | `SEC-07.a…c`: formula prefixes neutralised in the CSV export, `currency` column present, watermarked JSON export, exports and reconcile gated to the operator role |
| REG-01 | `REG-01.a…d`, `BROWSER-mobile.c`: donor total excludes sponsor match, flags zero and enforced by SQLite `CHECK`, failed/canceled payments issue no receipt, live outcome `422`, tax toggle `400`, `PAWDIVIDEND_LIVE_MODE=1` aborts startup |


---

## 3. Reproducing the original Critical and High defects against the corrected implementation

Each row repeats the Phase 2A reproduction against the current candidate. The Phase 2A behaviour is recorded in `artifacts/public/phase2b_before_fix_evidence.json`; the current behaviour below is what I observed myself.

| Defect | Phase 2A behaviour | Independent reproduction against the candidate | Result |
|---|---|---|---|
| SEC-01 shared sandbox | A campaign created in one context appeared in another | Workspace A created `cmp_…`; workspace B's bootstrap did not contain it; B's attempt to fund that identifier returned `400 Campaign not found`; the two workspaces had different SQLite paths | Not reproducible |
| SEC-02 broad bootstrap / cross-org write | Global contributions and receipts returned; rescuer wrote into a foreign organization (`200`) | Donor bootstrap returned only the caller's contributions and a seven-field organization projection; rescuer animal and need writes to `org_us_austin_demo` / `org_sabah_shelter` returned `403` | Not reproducible |
| SEC-03 global reset | Reset in B wiped A's campaign | B's operator reset returned `200` and cleared B; A's campaign survived; reset while a write was in flight returned `409`; a donor reset returned `403`; a second immediate reset returned `429` | Not reproducible |
| SEC-04 traversal image / raw error | `../../…png` accepted (`200`); a non-image produced a raw Pillow path in a `500` | Traversal and `pyproject.toml` filenames both returned `400 Select a bundled synthetic portrait`; a valid portrait returned `200`; an injected unexpected exception produced `500` with the fixed text "The sandbox could not complete that request." | Not reproducible |
| FIN-01 currency mixing | USD + MYR gifts both raised one `funded_cents` by 400 minor units while both flags read true | Mismatched gift returned `409` with **zero** ledger rows written (`30 → 30`); an unsupported ISO code returned `422`; reconciliation published per-currency totals only, matched each need total, and exposed no scalar across currencies; relabelling one MYR need as USD failed reconciliation with `need_balance` and `posting_campaign_currency` | Not reproducible |
| FIN-02 expired pool matched / silent early close | A past-dated campaign matched 100; a future campaign closed silently with a grant | With `expires_at` moved to yesterday a required-match gift returned `409`; an optional gift settled with `matched_cents = 0`; closing after the deadline succeeded with no early reason; closing before the deadline without a reason returned `409`; with the injected clock, one microsecond before expiry matched 100 and at exact equality matched 0; a campaign whose `starts_at` was in the future refused to match | Not reproducible |
| FIN-03 suspension not propagated | Suspended administering charity still matched and received two reversion grants | Suspending `org_kl_paws` blocked approval of a dependent need (`400`), gifts (`409`) and match on `need_03` (`409`); historical Penang postings kept `org_kl_paws` as their recorded route and still reconciled; reinstatement restored approval | Not reproducible |
| FIN-04 post-close refund stranded capacity | Closed pool showed 100 remaining and `reconciled_exact = true` | Close → refund: status `closed_with_post_close_adjustment`, `returned_to_sponsor_cents = 100`, `remaining_pool_cents = 0`, `reconciled_exact = true`, one statement plus one `sponsor_adjustment`, donor correction `-100` superseding the original acknowledgment; a duplicate reversal returned `400`; closure replay returned `already_settled = true` | Not reproducible |
| FIN-05 silent retry replay / zero match | A changed amount replayed the original gift; a required match settled at zero | Same key and payload replayed the identical contribution and receipt; a changed amount returned `409`; a different actor with the same key created a separate contribution; a required match filling the remaining need returned `409` and created no contribution | Not reproducible |
| ML-01 overclaimed Austin evaluation | 814 repeat-animal and 451 censored episodes in test; `ci_95` served at runtime | Independent re-run reproduced the frozen cohorts and all reported metrics; the runtime exposes no probability, no `ci_95` and no per-animal score | Not reproducible (residual external-validity gap remains, Section 6) |
| ML-02 age cliff | Score jumped 0.0650 across a 36-month boundary and drove grant ordering | `age_months = 36.0` and `36.01` return byte-identical structures; settlement orders by documented welfare with organization rotation | Not reproducible |
| SCI-03 ledger/simulator divergence | Two allocation implementations with different penalties | Settlement and `simulate_policy_allocation` both call `allocate_reversion_grants`; a fixed cohort reproduced identical need IDs and cent amounts in the allocator and in the posted ledger | Not reproducible |


---

## 4. The six invariants, as I tested them

**Currency segregation (FIN-01).** Creation requires an explicit code; campaign scope must match its currency; a need inherits its organization's currency; a gift must agree across request, campaign and need. Each posting derives its currency from the campaign row rather than from the request, and `_insert_ledger` rejects a contribution whose currency or organization disagrees. Receipts, ledger rows, campaign pools, statements and exports all carry a code, and the operator summary is keyed by currency with no scalar across currencies. My independent corruption probe (relabelling an MYR need as USD) and the register's equal-and-opposite probe both fail reconciliation.

**Campaign expiry (FIN-02).** Matching uses the half-open interval `starts_at <= UTC now < expires_at` inside the same serialized transaction that writes the gift, tested with a forwarded deadline in the database and with the injected clock at ±1 µs. Early closure requires a 3–200 character reason that is stored on the campaign and written to the audit log. Settlement is operator-triggered; the register and transition document say so, and I confirmed that no background scheduler creates grants.

**Beneficiary authorization (FIN-03).** Route resolution (`eligibility.NEED_ROUTES`) requires a verified organization in the need's currency and, for an independent rescue, a verified registered administering charity in the same jurisdiction and currency. The resolved administering charity is snapshotted on the contribution, the reservation and every posting, and reconciliation re-verifies the lineage. A suspension blocks approval, gift and match at the next serialized transaction; reinstatement revalidates. A child rescue may be recorded under an unverified charity but cannot itself be verified (`400`) until the charity is verified. Shared-shelter needs take their organization's region (`need_18 → Selangor`), never a synthetic `ALL`.

**Session isolation (SEC-01/02/03/05/06).** A 32-byte URL-safe capability is the only dispatch key; no request-supplied identifier selects a database. Each workspace is a private copy of a deterministic seed with its own connection, lock and WAL files. Cookies are `HttpOnly`, `SameSite=Strict`, `Path=/api`, and `Secure` only when configured. Writes require the demo-intent header plus same-origin and non-cross-site checks. Body cap (32 KiB → `413`), per-workspace rate limit (180/min → `429`), in-flight bound (8), table quotas (40 organizations → `429`; 35 creations then rejection), session cap, TTL cleanup and reset cooldown behave as documented. I confirmed the reset is refused (`409`) while a write is in flight.

**Reconciliation.** Every ledger posting is classified against an explicit posting-rule table; unpaired sponsor-to-charity transfers, contribution lineages, receipt ownership, correction lineage, need balances, campaign disposition and per-campaign posting totals are re-derived from rows. A terminal campaign must have zero available balance and exactly one sponsor statement. I confirmed detection of injected equal-and-opposite need errors, need currency relabelling, currency corruption of postings and a removed retained balance. I could not make a forged held-balance scalar create spendable funds: the scalar is netted against the pool, and a closing campaign granted exactly `settled − matched` (4,900 of 5,000 with 100 matched).

**Receipt integrity.** Donor acknowledgments carry the simulated watermark, `donor_gift_cents` equal to the personal gift and the sponsor match only as an informational field; corrections are append-only with negative amounts and `supersedes_receipt_id`; sponsor statements are separate and owned by the sponsor. SQLite `CHECK` constraints reject `tax_deductible = 1` and `official_tax_receipt = 1` even under direct SQL. Failed and canceled attempts issue no receipt. A live outcome is rejected (`422`), the tax-receipt toggle is refused (`400`), and `PAWDIVIDEND_LIVE_MODE=1` aborts application startup — verified in a subprocess.


## 5. Desktop and mobile workflows, executed independently

Two headless Chromium processes and three contexts against a fresh loopback server.

- **Mobile 390×844.** The workspace opened with no session already present, five ARIA tabs and four live regions; the session cookie was invisible to script. A donor gift of `12.50` produced "Personal Gift (Donor Receipt Total): RM 12.50" plus "Sponsor Matched Separately (NOT included in donor gift)", and the checkout offered only MYR pools for the selected MYR need. A simulated failure produced "No Receipt Issued". Arrow-key navigation moved the tab selection. A new animal appeared preselected in the funding-need form, the need was approved by the operator, funded from a new pool, and the operator panel showed `PASS`. Early closure with a typed reason produced `expired settled`, and the CSV export contained a `currency` column. No horizontal overflow at first paint or after the full journey; minimum control height 44 px; zero console or page errors.
- **Desktop 1280×800, separate browser process.** The operator view showed currency-separated KPIs and did **not** contain the mobile workspace's campaign or need. A third context also saw nothing from the mobile workspace. Resetting the desktop workspace cleared only the desktop workspace; the mobile campaign survived. A complete desktop journey (intake → need → sponsor pool with preview → approval → gift → `PASS`) then ran inside that fresh workspace, and the research tab rendered its chart and policy table while labelling the output as simulated.
- **Not covered.** Real touch and virtual keyboard behaviour, iOS Safari/PWA installation, VoiceOver/NVDA announcement quality, first-time-user comprehension. This is UX-03.

## 6. Scientific claims: research models versus the deployed engine

The separation is real, not only wording. `src/pawdividend/intelligence.py` contains no fitted parameters, no model file and no probability; my `science_and_runtime_claims` check confirmed that no serving module imports LightGBM, ONNX Runtime or Torch, and that `austin_open_adoption_model.json` is not loaded at runtime. Funding decisions use documented welfare weights plus an organization rotation penalty. The register, model register and reports consistently label the Austin work as research.

Independent re-execution of `scripts/21_revalidate_austin.py` reproduced the frozen cohort fingerprints exactly and every published figure: forward 21,805 episodes (21,788 scored; 874 from animals seen pre-2021; 17 unknown), unseen 20,931 (20,916 scored; zero pre-2021 identities; 15 unknown); AUROC/Brier 0.5000/0.2430 and 0.5000/0.2449 for training prevalence, 0.5077/0.2458 and 0.4946/0.2482 for the fixed rule, 0.6452/0.2305 and 0.6433/0.2322 for logistic, 0.7372/0.2042 and 0.7372/0.2050 for the calibrated tree; 11.9 s wall and 651 MB peak RSS locally, against the reported 11.2 s and 647 MB.

The uncomfortable facts are disclosed rather than hidden: the evaluation years (2021–22) were available to earlier development fits, so this is not a prospectively untouched external test; transfers, return-to-owner and euthanasia sit inside a negative label as competing outcomes; AUROC near 0.74 on a US municipal cohort does not establish Malaysian adoption probability, welfare benefit or donor response. I accept ML-01's remediation on that basis and record the external-validity gap as an open evidence question for any predictive claim, not a defect in the candidate. I also accept SCI-02: `falsif*` wording is gone from the product, storyboard, claims register and app, and the paired estimate, standard error and power limitation are stated; one occurrence remains in the superseded historical notebook (NEW-04).


## 7. Concurrent-session, capacity and adversarial results

All figures below are from my own harness on this machine, in-process, with real isolated SQLite files and no network.

| Test | Result |
|---|---|
| 16 workspaces, 8 threads, each approving a need and making a matched gift | All 16 settled; every workspace reconciled exactly; each workspace's `need_21` balance differed (274, 276, 278 … 304 minor units), proving no cross-workspace visibility |
| 8 simultaneous retries of one idempotency key in one workspace | Exactly **one** contribution and one receipt; all eight responses `200`; need funded 500 (250 gift + 250 match) |
| Concurrent refund and reversal of the same contribution | One `200`, one `400`; exactly one correction notice; reconciliation exact |
| Capacity with `max_sessions = 24` after 16 workspaces were open | Eight further anonymous workspaces opened, the ninth returned `429` |
| Capacity with `max_sessions = 12` and a controllable clock | 12 opened, 13th `429`; after TTL expiry a new workspace opened and expired databases were removed from disk |
| Rate limit | 180 requests accepted then `429`; a second workspace was unaffected |
| Table quota | 35 organizations created, 36th `429`; 40 rows total (5 seeded + 35) |
| Reset while a write is in flight | `409` until the write completed, then `200` |
| Request body over 32 KiB | `413` |
| Missing intent header, foreign `Origin`, `Sec-Fetch-Site: cross-site` | `403` each |
| Forged held-balance scalar then close with consent | Granted exactly 4,900 of a 5,000 pool with 100 matched; no value created |
| Tampered `unallocated_retained_cents` on a closed campaign | Detected: `reconciled_exact = false`, remaining pool 5,000 |
| Unverified / foreign organization writes | `403` (`400` for a need approved against an unverified organization) |

**What these tests do not establish.** They are single-process, single-host, in-process ASGI calls with a synthetic seed. They say nothing about a production reverse proxy, TLS, container memory ceilings, a cold container start, multi-worker deployment (the session registry is in-process, so a restart or a second worker orphans workspaces by design), or a real network attacker. Those remain public-hosting blockers (SEC-05, SEC-09, OPS-01).

## 8. The single limitation requiring owner approval

**UX-03 — physical device and assistive technology coverage.** Every automated accessibility and responsive check I could run passed: 44 px minimum control height, no horizontal overflow at first paint or after a full journey, ARIA tablist with arrow-key traversal, five named panels, live regions for receipts and toasts, every visible input named by `aria-label`, a wrapping `<label>` or visible button text, and zero console or page errors. What has **never** been exercised is a real phone, a real screen reader, and a real first-time user.

**Consequences of accepting it.** These are the practical results of a waiver, not hypotheticals:

1. **Touch and layout risk stays with the owner.** Emulation cannot reveal iOS Safari viewport-unit, safe-area, on-screen keyboard, momentum-scroll or `position: sticky` behaviour on the donor checkout panel; a sticky panel plus a numeric keyboard is the most likely real-device breakage in this interface.
2. **Assistive-technology equality is unverified.** The tablist, live regions and labels are present in the DOM, but whether VoiceOver or NVDA announces a tab change, the receipt watermark, or the "Sponsor Matched Separately" line in a comprehensible order is unknown. No WCAG conformance claim can be made, and a judge or reviewer who tests with a screen reader could find a defect that the automated suite reported as passing.
3. **First-time comprehension is untested.** A single technical reviewer plus automated geometry is the entire usability evidence. The Phase 2A finding was specifically that a newcomer had to infer currency, role and match; the interface now guides that, but nobody outside the implementation team has confirmed it.
4. **The risk is reputational and to the judging score, not financial.** No money and no personal data are at stake in the synthetic sandbox. The exposure is a lost usability rating (the category is worth 20% of the rubric) or an accessibility complaint after publication.
5. **A waiver must be recorded, scoped and dated.** It should name who accepted it, which checks remain open, and that it expires if the interface changes materially. Silently treating UX-03 as "remediated" would misrepresent `reports/phase-2br-remediation-findings.md`, which currently and correctly labels it an accepted limitation rather than a fix.

**My recommendation on this item:** do not block a *local* review candidate on it; treat it as an explicit owner decision required before any *public* link is shared, with a stated plan (one physical iOS device, one Android device, one VoiceOver or NVDA pass, one naive first-time user) and the option to accept it in writing with the residual risk recorded. Accepting it does not require code changes and does not weaken any financial or isolation control.


## 9. Proposed public artifacts: leakage, licensing, secrets and weights

**Data leakage.** I drew 240 restricted needles from the local competition archives (random PetFinder `PetID`s, `RescuerID`s and 60-character description prefixes) and searched `src/pawdividend/`, `artifacts/public/`, `notebooks/`, `reports/`, `research/`, `doc/` and `README.md`: **zero hits**. `notebooks/phase_2b_austin_reproducible.ipynb` has six code cells and **zero stored outputs** and never references PetFinder or competition data. All 16 procedural portraits match the 16 hashes in the asset register, with no unregistered portrait present.

**Restricted weights.** `artifacts/public/` contains no `.onnx`, `.pkl`, `.joblib`, `.npy`, `.pt`, `.parquet` or `.db` file. The restricted artifacts (`mobilenet_v3_large_emb.onnx`, `bench_adoption_lgbm.txt`) live only in `artifacts/private/`, which is gitignored. The only model file under `src/` is the 3.7 KB Austin coefficient JSON, which is not loaded at runtime and is not in the staged candidate.

**Secrets.** A pattern scan for live keys, cloud access keys, private-key blocks and GitHub tokens found only (a) the guard rejecting `sk_live`/`pk_live` strings in `payment_adapter.py`, (b) a test fixture string, and (c) prose in `reports/phase-1-findings.md`. No credential material is present. Encryption material is generated per `PrivacyService` instance and is not committed.

**Staged candidate.** `scripts/23_stage_sandbox_candidate.py` into a fresh directory produced 43 files and 20 pinned packages; every hash matched `artifacts/public/phase2b_serving_manifest.json` and every staged file matched its repository source. `requirements-serving.txt` exists only in the staged directory because it is generated there (NEW-03).

**Licensing.** Here the package is genuinely incomplete. There is **no `LICENSE`, no `LICENSE-DOCS`, no contributor agreement and no signed grant**; `pyproject.toml` asserts `license = { text = "MIT" }` without a licence file. `THIRD_PARTY_NOTICES.md` is an honest inventory, not a licence-text bundle, and states that publication rights are pending. ImageNet-derived ONNX redistribution rights are unverified and the artifact is correctly excluded. The 16 authored portraits need a confirmed author and grant. No SBOM, OS-package scan or base-image review exists because no image has been built. My view matches the register's partial disposition: the *content* of the proposed specimen is clean; the *rights* to publish it are not established.


## 10. Competition rubric, rescored independently

**Documentation inventory.** Read: the organizer announcement as transcribed in `research/competition-compliance-checklist.md` (dates, deliverables, judging categories), the storyboard, the claims register, the Austin notebook, the licence registers and `reports/competition-readiness-scorecard.md`. Independent corroboration came from a third-party competition tracker (Tavondo), which lists: prize **$50,000**, registration opens **2026-12-15**, final submission **2027-02-28** in UTC, judging by "PetFinder.my and Kaggle reviewers on a 100-point rubric", **teams up to 5**, **up to 5 submissions a day**, host PetFinder.my, and eligibility explicitly **unconfirmed**. It also reinforces that the task is to "deliver a complete, low-cost fundraising system whose ML does meaningful work and can be tested on fresh inputs", pairing a live demo with an end-to-end public notebook, validation and error analysis, a short video and a cost-versus-funds estimate "without using live PetFinder.my data or endpoints".

**Authoritative sections still missing.** The tracker shows Kaggle exposes five controlling pages, none readable by this reviewer (direct requests were already recorded as inaccessible in Phase 2A): **Overview** (description, prizes, submission summary), **Data** (dataset terms, permitted data), **Evaluation** (exact rubric, weights, rating definitions), **Judges** (who scores, how), **Rules** (competition-specific and general rules, eligibility, team and entry requirements, IP and winner obligations), **Tracks & Awards** (categories, special awards, obligations) and **Submission Requirements** (what must be attached, whether the notebook must be public and runnable, whether a hosted URL is mandatory). Missing in consequence: eligible jurisdictions and entrant types; whether a simulation-only interactive system is acceptable when the announcement says "live demo"; whether app code outside the notebook must live in a public GitHub repository under a stated licence; the exact licence winners must grant PetFinder.my; whether the sandbox counts as a "working digital fundraising system"; special-award criteria (community activity, paid features); and the authority of any extension notice.

**Uncertainty that most affects scoring.** Two items are unresolved by any evidence available to me: (1) whether judges will accept a rules-based welfare engine as the "ML that does meaningful work", given the organizer language about a data-science or ML prototype tested on fresh inputs; (2) whether a hosted demo that accepts fresh inputs but disables all payment rails satisfies "live demo". Both are eligibility questions for the organizer, not engineering ones.

### 10.1 My independent rescore

| Category | Weight | Rating | Points | Why |
|---|---:|---:|---:|---|
| Data Science and Modeling | 30 | 2/4 | 15.0 | Leakage-audited research, grouped holdouts, ablations, a re-frozen competing-risks-aware Austin evaluation with cluster intervals and an honest negative result, independently reproduced. Against that: the deployed system serves no learned model, AUROC ≈ 0.74 on a US municipal cohort with no Malaysian validation, the restricted benchmark has no fresh cohort, and the notebook-to-app linkage is unconfirmed. |
| Impact and Viability | 30 | 1/4 | 7.5 | Clear mechanism and careful charity/operator separation; zero empirical evidence on donor conversion, sponsor demand, partner cost or care outcomes; subsidy gap in every modelled scenario; no confirmed payer, charity partner or legal sign-off. Rewording improved accuracy, not evidence. |
| Functionality and UX | 20 | 3/4 | 15.0 | Isolated workspaces, full four-role journey on desktop and mobile, currency-aware checkout, separated receipts, `PASS` reconciliation and scoped exports verified independently. Conditional on an authorized hosted URL; without one this falls to 2/4. Physical-device and assistive-technology checks open (UX-03). |
| Operating Cost and Margin | 10 | 2/4 | 5.0 | Transparent standalone/integrated estimates with explicit gaps and local measurements I reproduced within noise. But no vendor quote, no measured public traffic, no payer, and every scenario is subsidy-negative — a credible model of a service that does not yet pay for itself. |
| Write-up and Video | 10 | 1/4 | 2.5 | Accurate storyboard exists; no write-up, no recorded video, no public notebook URL, no repository, no licence grant. |
| **Total** | **100** | | **45.0** | Independent Phase 2B-R assessment of the local candidate |

**Sensitivity.** 40 if the demo is never hosted (UX falls to 2/4) or if a judge rejects the research/deployment separation outright. 50–52 if hosting is authorized and a reviewer credits the Austin work as the data-science contribution. I cannot exceed 52 on current evidence because Impact and Viability carry 30% and remain unevidenced. The implementation agent's 50/100 lies inside the plausible range but, in my view, over-rates Operating Cost and Margin; the 5-point difference sits inside a 10% category and changes no gate decision.


## 11. Findings raised by this review

| ID | Severity | Evidence | Remediation required | Blocking |
|---|---|---|---|---|
| **NEW-01** | Low | `SEC-06.c` fails: `/api/*` workspace responses carry `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` and `Referrer-Policy: no-referrer`, but **no `Content-Security-Policy` and no `X-Frame-Options`**. The HTML shell, static assets and `/api/health` do carry both (`X-Frame-Options: DENY`, `frame-ancestors 'none'`). Cause: the `SandboxWorkspaces` dispatcher is registered with `add_middleware`, so it sits outside the HTTP middleware that adds those headers and short-circuits `/api/*` before it runs. | Add the two headers in the dispatcher's `secured_send`, or register the header middleware outside the dispatcher. Correct the SEC-06 claim from "all responses" to what is actually sent until then. | **No** for the local sandbox (JSON + `nosniff` + `no-store`, no demonstrated exploit). **Yes — Low, must fix** before any hosted URL, where the register's own SEC-06 criterion is "all responses include hardened security headers". |
| **NEW-02** | Low (traceability) | The register cites eight paths that do not exist: `scripts/21_revalidate_adoption_isolation.py`, `scripts/22_revalidate_deployable_model.py`, `scripts/24_verify_release_candidate.py`, `doc/release-allowlist.md`, `doc/economics-and-scientific-claims-register.md`, `artifacts/public/phase2b_adoption_isolation_revalidation.json`, `…phase2b_allocation_revalidation.json`, `…phase2b_benchmarks_and_economics.json`. `config.AUSTIN_OPEN_MODEL_V2_PATH` also points to a missing file. Actual equivalents exist for some (scripts 21–23, the claims register, `phase2b_resources_and_economics.json`). | Reconcile register references with real paths; either produce the missing verification script and allowlist document or delete the claims that depend on them. | **Yes — submission** (the final artifact inventory and evidence trail must be traceable); not a runtime defect. |
| **NEW-03** | Info | `requirements-serving.txt` appears in `phase2b_serving_manifest.json` but not in the tree; it is written by the staging script. Re-staging reproduced the identical 43-file manifest. | Record the staging command as the manifest's provenance, or version a copy of the dependency file. | No. |
| **NEW-04** | Low (claims hygiene) | One surviving "EXP-008 ML donor targeting falsification" phrase in the markdown of the superseded `notebooks/phase_1_kaggle_reproducible.ipynb`. The notebook is excluded from the allowlist and labelled historical, and no other active document uses `falsif*`. | Correct or delete the phrase, or mark the notebook unmistakably as superseded in its first cell. | No; **submission hygiene** only. |
| **NEW-05** | Info (verification) | The claim that eleven regression cases failed against a "preserved Phase 2A audit checkout" cannot be checked: the repository has no commits (branch `main`, everything untracked), no baseline tree and no diff. The reverification plan asks for baseline and candidate runs from separate trees. | Commit the candidate and keep the adjudicated baseline exported alongside the diff, so a later reviewer can re-run the before/after comparison. | No for the local gate; **yes** for the "versioned, diffable candidate" requirement in the remediation plan's independent re-review section. |

## 12. Review conclusion

1. **Financial and isolation controls hold.** Every Critical and High defect that the Phase 2A audit recorded in currency handling, expiry enforcement, beneficiary authorization, post-close disposition, retry semantics, workspace isolation, image handling and error disclosure was reproducible in the baseline and is **not** reproducible against this candidate under independent adversarial scenarios.
2. **One register claim is overstated** (SEC-06 headers, NEW-01). It is minor, easily fixed, and does not touch money, identity or isolation.
3. **The science is honestly bounded.** The runtime serves documented welfare rules and no fitted model; the Austin work is research with reproduced, modest metrics and disclosed limitations. No probability, interval or Malaysian claim is made anywhere in the product.
4. **Release readiness is not established.** Fourteen findings remain partially remediated, one limitation requires an explicit owner waiver, and the authoritative competition rules — including whether this class of submission is eligible at all — cannot be read by me or, apparently, by anyone on this project so far.
5. **Nothing was published, spent, hosted, submitted or connected to a live rail during this review.** Live fundraising, real payments and official receipts remain disabled and were re-tested as disabled.

See [phase-2br-readiness-scorecard.md](phase-2br-readiness-scorecard.md), [phase-2br-remaining-blockers.md](phase-2br-remaining-blockers.md) and [phase-2c-release-recommendation.md](phase-2c-release-recommendation.md).

