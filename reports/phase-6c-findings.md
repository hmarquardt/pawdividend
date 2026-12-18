# Phase 6C — findings, deployed revision and completion report

**Date:** 2026-12-18 · **Status: deployed and verified; STOPPED AT THE VIDEO PRODUCTION READINESS GATE.** Repository private; no Kaggle submission; no real fundraising or official tax receipts; no final video rendered.

**Exact deployed revision:** `06cb9ab6c484a8d4030ed6ca9aebc3491c77f227` · **Cloudflare Worker version:** `46c42184-68da-4a84-a653-13061a4f4e60` · **Live:** https://pawdividend.elasticbanana.com/ (custom domain attached; `/version.json` → commit above, `mode: sandbox_simulated_only`; `/api/health` → `live_fundraising_enabled: false`). No new infrastructure, subscriptions or paid inference services were created.

## 1. Model uncertainty handling corrections (shipped)

Retained the Phase 6B release candidate and its validation evidence. `pawdividend.care_runway` and the intake UI now behave as follows:

| Requirement | Shipped behaviour |
|---|---|
| Low-information profiles abstain from an actionable ML target | `input_completeness: low_information` (3+ optional inputs unknown) → `target_decision: manual_required`, `abstained_from_target: true`, `suggested_target_cents: null`, both buffer targets `null`, with a plain-language reason. Manual budgeting is always offered: operator-selected care days × operator-supplied daily cost (integer cents internally, currency units in the UI). |
| Partial profiles require manual selection when missing inputs matter | `input_completeness: partial` → enumerate plausible alternative values for missing inputs alongside the as-reported unknown encoding (robustness, not imputation); compute typical/conservative target ranges. If relative span > **20%** or any alternative quantile is unreached → `target_decision: manual_required`, no model target, ranges and reason shown. Otherwise the suggestion is shown with a non-material sensitivity range. |
| No silent imputation / no invented information | Unknown inputs remain `null` in `inputs_used`. The sensitivity check is explicitly documented as a robustness screen; alternative values are not stored as animal characteristics. |
| Reached vs unreached quantiles | Every quantile returns `{days, reached_within_horizon}`. Unreached → `days: null`, `reached_within_horizon: false`; never `84`. Choosing a scenario whose quantile is unreached yields `manual_required` with a not-reached explanation. |
| Expected duration restricted to horizon | `expected_days_restricted_to_horizon: true`, `expected_days_horizon_days: 84`, `expected_days_note` (restricted mean survival; beyond day 84 right-censored), plus UI wording. |
| Exit ≠ all care obligations ended | `interpretation_notes` state that shelter exit (especially a transfer) does not necessarily end all care obligations; shown in the UI output. |
| Intake time vs remaining time | `interpretation_notes` and UI state the model estimates duration from intake, not remaining care time for an animal already in care. |
| Horizon-truncation wording corrected | Phase 6B report and model card now state that all coverage/pinball figures are restricted to the 0–84 day outcome (observed durations capped at 84; unreached quantiles evaluated at the 84-day cap in validation code); the shipped scorer marks reach explicitly. |

Financial allocation, welfare rules and eligibility were not modified (verified by regression tests and live reconciliation).

**Representative API behaviour** (operator daily cost RM 25.00 = 2500 cents):

| Profile | target_decision | suggested target | Notes |
|---|---|---:|---|
| Complete: Dog 24 mo, mixed Yes, neutered Yes, stray, normal | recommended | RM 525.00 (21 d × RM 25) | typical; conservative RM 1,050.00 (42 d) |
| Partial: mixed + neutered unknown | manual_required | — | conservative range RM 875–1,225 (span 0.333 > 0.20) |
| Partial: neutered unknown only | recommended | RM 525.00 | sensitivity span 0.154, non-material, range shown |
| Low information: only species Dog | manual_required | — | manual budgeting: 30 d × RM 25 = RM 750.00 |
| Horizon-limited: Dog 0 mo, stray, other condition | recommended (typical) | p80 only | p90 unreached within 84 days → `days: null`, conservative scenario requires manual selection |

## 2. Product usability pass (shipped)

- Daily care cost entered in normal currency units (`25.00` with live `MYR`/`USD` label), converted to integer cents for the API; integer-cent accounting preserved. Manual budgeting also displays `30 days × RM 25.00/day = RM 750.00` live.
- The calculation is explicit in the output: `Suggested target = 14 days × RM 25.00/day = RM 350.00`; expected cost is shown as expected days × operator cost; operator-supplied cost is labelled “not a model estimate”.
- Stale recommendations are invalidated: changing linked animal/org/currency, species, age, intake type, condition, mixed, neutered, daily cost or scenario hides the recommendation and shows “Inputs changed — recalculate …”.
- Explicit acceptance and editing preserved: “Use suggested target (RM 350.00)” button fills the need target; the operator can overwrite it; the need endpoint stores the operator value verbatim. Low-information/material profiles show no model acceptance button.
- Phase 4 photographic identity and mobile-first layout preserved; no horizontal overflow on mobile (verified in production browser suite).
- Technical methodology moved out of the intake workflow into the Impact & Economics tab (“Care runway planner — methodology and limits” card) and `doc/care-runway-model-card.md`.

## 3. Verification on the actual Cloudflare runtime

**Local workerd (real local `pywrangler dev`, not the Durable Object emulator):**

| Suite | Result | Evidence |
|---|---|---|
| Phase 6C care-runway/portrait/label/safeguard acceptance | **43/43** | `artifacts/public/phase6c_workers_local_acceptance.json` |
| Workerd runtime validation (personas, accounting, DO SQLite export→restore, 5 concurrent users) | **30/30** | `artifacts/public/phase6c_workers_runtime_validation.json` |

Verified on workerd: model load from bundled `care_runway_artifact.py`; pure-Python vs LightGBM/Worker arithmetic parity (complete, partial-mild, partial-material, missing-input, horizon-limited typical/conservative, manual fallback); manual budgeting 30 × 2500 = 75000; need target acceptance (75000, 90000 edited, 52500 suggested) stored verbatim; portrait selection `pet_01_bintang.png` → 200 through the ASSETS architecture, traversal name → 400; corrected adoption label (complement equals 1 − P(no adoption), “non-adoption” band); currency isolation (cross-currency 409); live payment 422; failed payment no receipt/no match; tax toggle 400; planner writes nothing (reconciliation identical); workspace isolation.

**Production (https://pawdividend.elasticbanana.com/, post-deploy):**

| Suite | Result | Evidence |
|---|---|---|
| Live API acceptance (`scripts/61`, `--expected-commit`) | **43/43** | `artifacts/public/phase6c_live_acceptance.json` |
| Live workerd validation (`scripts/40 --skip-local-export`) | **25/25** | `artifacts/public/phase6c_live_validation.json` |
| Revision state (`scripts/44`) | **6/6** | `artifacts/public/phase6c_revision_state.json` |
| Production browser acceptance (`scripts/62`) | **64/64** | `artifacts/public/phase6c_production_browser_evidence.json` |
| Repository suite | **153 passed** | includes Playwright E2E, release verifier tests, web-standards tests |
| Release verifier (`scripts/31`) | passed, 0 errors | 54 runtime files, 102 scanned, 206 leak needles |
| Git history audit (`scripts/32`) | passed, 0 findings | `artifacts/public/phase2c_git_history_audit.json` |
| Elastic Banana web standards | `tests/test_phase2c_web_standard.py` passed (single h1, viewport, manifest, a11y, offline posture) | included in suite |

**Production browser contexts and screenshots** (`artifacts/public/phase6c_production_screenshots/`, 22 PNGs):

- **Fresh desktop (1280)** — hero/cards, all 5 sections; portrait intake with corrected label (`1280-portrait-intake.png`); planner complete with formula (`1280-planner-complete.png`); accepted + edited target (`1280-target-accepted-edited.png`); partial-material abstention (`1280-planner-abstain.png`); manual budgeting (`1280-manual-budget.png`); stale invalidation (`1280-planner-stale.png`); need submitted (`1280-need-submitted.png`); operator approval (`1280-operator-approved.png`); sponsor-backed receipt with separate match (`1280-sponsor-backed-receipt.png`); operator reconciliation PASS (`1280-operator-reconcile.png`).
- **Returning desktop (1280, carried session)** — workspace and planner panel verified (`1280-80-returning-context.png`).
- **Fresh mobile (390)** — boot, portrait intake, planner complete and target acceptance (`390-portrait-intake.png`, `390-planner-complete.png`, `390-target-accepted-edited.png`, `390-20-planner-mobile.png`), no horizontal overflow.
- **Returning mobile (390)** — boot, hero, no overflow, planner panel (`390-80-returning-mobile.png`).

Only filtered console message: Cloudflare's edge-injected RUM beacon (`static.cloudflareinsights.com`), blocked by the site CSP; no application console/page errors.

**Rollback:** none required — all critical acceptance checks passed. The previous production revision remains available via Cloudflare version history; rollback would re-deploy the prior validated build without DNS changes.

## 4. Competition evidence refresh

| Artifact | Update |
|---|---|
| `reports/phase-5a-final-writeup.md` | Final implementation revision (~1,380 words): research-driven decision not to deploy donor-targeting ML; multi-shelter Care Runway Planner; comparative validation vs baselines; Dallas calibration limit; responsible abstention and operator control; compact inference; updated production evidence; no claim of measured donation/adoption/welfare uplift or Malaysian validation |
| `reports/phase-5a-judge-readme.md` | 60-second path now includes the planner; updated AI layer table; evidence table (64/64 browser, 43/43 live API, 25/25 live validation, 153 tests, 30-cell/6-figure notebook) |
| `doc/care-runway-model-card.md` | Added Phase 6C shipped behaviour, deployed revision, verification and residual limits |
| `reports/phase-5a-rubric-review.md` | Added §8 Phase 6C refresh with authoritative-rubric framing, ranked differentiating evidence and remaining weaknesses |
| `notebooks/phase_5a_competition_notebook.ipynb` | 30 cells (was 25), 6 figures, 0 errors locally; new Part 4 reproduces the planner from the shipped artifact, checks sensitivity/abstention and compares against baselines; `artifacts/public/phase6c_notebook_validation.json` |
| `doc/notebook-verification-procedure.md` | Still requires the two hash-checked Austin CSVs; Part 4 additionally needs the three public JSON artifacts (`care_runway_release_v1.json`, `phase6b_release_candidate.json`, `phase6b_ablation_and_temporal.json`) or env vars `PAWDIVIDEND_CARE_MODEL` / `PAWDIVIDEND_CARE_ARTIFACTS_DIR` |
| `reports/phase-6c-video-storyboard-amendment.md` | Concise amendment showing the ML-powered Care Runway Planner as a central product capability inside the approved 2:50 storyboard |

## 5. Final model claims (precise wording for judges)

**We claim:** a weekly discrete-time competing-risks gradient-boosted model trained only on Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) public shelter records (180,371 harmonised dog/cat episodes; 84-day horizon) materially beats a species × age Aalen–Johansen baseline on internal chronological validation (adoption 84 d Brier 0.1735 vs 0.2316; AUROC 0.8154 vs 0.5757; duration MAE 16.89 vs 21.75 days; target-80 coverage 0.821; pinball q80 6.97 vs 9.47); transfers reasonably to Sonoma (Brier 0.1225 / AUROC 0.863) and **does not** calibrate to Dallas (Brier 0.3610 / AUROC 0.6263; adoption 4.1% predicted vs 39.6% observed; duration bias +18.5 days); ships as a 336 KB pure-Python artifact (2.1 × 10⁻⁸ parity, ~2.4 ms/profile) used only to suggest an operator-editable fundraising target; abstains on low information; requires manual selection under >20% missing-input sensitivity or unreached quantiles; and never enters eligibility, ranking, matching or funding.

**We do not claim:** Malaysian predictive validation or calibration; a guaranteed fundraising coverage probability; measured increases in donations, adoptions or animal welfare; that shelter exit ends all care obligations; or that the model estimates remaining care time for animals already in care.

## 6. Residual limitations

- US multi-shelter data only; external calibration failure on Dallas; missingness is a near-perfect shelter identifier (mitigated, not eliminated); 84-day horizon truncation; Phase 6A.1 external domains were previously examined, not untouched holdouts.
- Operator daily costs are operator-supplied and not validated; no Malaysian cost data.
- No prospective untouched external holdout; subgroup calibration varies (e.g., Dallas cat duration bias +36 days).
- Official Kaggle-page saved-file verification remains an owner-assisted submission gate; the repository remains private and nothing was submitted.
- Video production remains paused at the owner creative/soundtrack gate; this phase only amends the storyboard.

## 7. Evidence index and reproduction

| Item | Path |
|---|---|
| Phase 6C findings (this report) | `reports/phase-6c-findings.md` |
| Storyboard amendment | `reports/phase-6c-video-storyboard-amendment.md` |
| Acceptance scripts | `scripts/61_phase6c_workers_acceptance.py`, `scripts/62_phase6c_production_browser.py` |
| Prior model/validation scripts | `scripts/58_phase6b_release_candidate.py`, `59_phase6b_ablations_temporal.py`, `60_phase6b_planner_examples.py` |
| Evidence artifacts | `artifacts/public/phase6c_workers_local_acceptance.json`, `phase6c_workers_runtime_validation.json`, `phase6c_live_acceptance.json`, `phase6c_live_validation.json`, `phase6c_revision_state.json`, `phase6c_production_browser_evidence.json`, `phase6c_notebook_validation.json` |
| Screenshots | `artifacts/public/phase6c_production_screenshots/` (22 PNGs) |
| Product code | `src/pawdividend/care_runway.py`, `src/pawdividend/app.py`, `src/pawdividend/static/{index.html,app.js}`, `src/pawdividend/models/care_runway_release_v1.json` |
| Tests | `tests/test_phase6b_care_runway.py` (17 tests), `tests/test_phase6a_investigations.py` |

**Reproduce deployment evidence:**

```bash
# local workerd
cd deploy/cloudflare && uv sync && uv run pywrangler dev --port 8787 --ip 127.0.0.1
.venv/bin/python scripts/40_workers_runtime_validation.py --base-url http://127.0.0.1:8787 --out artifacts/public/phase6c_workers_runtime_validation.json
.venv/bin/python scripts/61_phase6c_workers_acceptance.py --base-url http://127.0.0.1:8787 --out artifacts/public/phase6c_workers_local_acceptance.json
# production
.venv/bin/python scripts/61_phase6c_workers_acceptance.py --base-url https://pawdividend.elasticbanana.com --expected-commit 06cb9ab6c484a8d4030ed6ca9aebc3491c77f227 --out artifacts/public/phase6c_live_acceptance.json
.venv/bin/python scripts/40_workers_runtime_validation.py --base-url https://pawdividend.elasticbanana.com --skip-local-export --out artifacts/public/phase6c_live_validation.json
.venv/bin/python scripts/44_verify_deployed_revision.py --out artifacts/public/phase6c_revision_state.json
.venv/bin/python scripts/62_phase6c_production_browser.py
```

**Gate:** stopped at the **video production readiness gate**. Repository private; Kaggle not submitted; no real fundraising; no final video rendering.
