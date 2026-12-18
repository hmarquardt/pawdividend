# Phase 6A — mechanism selection decision report

**Date:** 2026-12-18 · **Status: STOPPED AT THE PHASE 6A MECHANISM SELECTION GATE.** Research decision only. No application redesign, no deployment, no paid runtime API, no change to financial safeguards, no manufactured Malaysian evidence. Production `PawDividend` remains the stable baseline; application repository remains private.

## 0. Authoritative rubric and decision criterion

The organizer's authoritative page ([PetFinder.my mobile rubric](https://secure.petfinder.my/mobile/kaggle_aifurgood.htm), saved as `research/competition-official/authoritative-rubric-2026-12-18.html`; excerpts in `.../authoritative-rubric-2026-12-18.md`) makes the test explicit:

- **Eligibility:** “Websites or apps with no data science or machine learning behind them are not eligible.” Required notebook must contain “the data analysis or model behind your system”.
- **Data Science & Modeling — 30%:** “Data science or ML solves a real part of the product rather than being bolted on, with sound validation, sensible baselines and honest error analysis.”
- **Impact & Viability — 30%:** “A viable path from user activity to funding, with realistic reasons to pay and practical safeguards against bots or abuse.”
- **Operating Cost & Margin — 10%:** prefers “cheap classical models, cached outputs and client-side inference” over “expensive API chains”.

**Therefore an enhancement must change a meaningful user decision — not add another advisory score — and must be validated against simple baselines with honest transportability limits.**

## 1. Recommendation

**Recommend Candidate B — Data-driven care runway and fundraising target planning — as the single Phase 6A enhancement, subject to owner approval.**

Reasons: (1) it delivers the strongest, clearest validated ML contribution of the two (adoption-at-84-days Brier **0.2008 vs 0.2557**, AUROC **0.7605 vs 0.5779** for the species×age baseline; consistent on unseen animals); (2) it changes a concrete **operator fundraising-target decision** in the existing need form (pre-fill/edit a defensible target plus a stated coverage buffer), rather than displaying a standalone score; (3) it reuses the existing public-domain Austin pipeline and frozen protocol, with clean licensing and negligible runtime cost; (4) it avoids donor targeting and the severe transportability problem of 2005 US direct-mail donor behaviour.

**Candidate A is not recommended as the primary enhancement** but is a useful uncertainty/scenario capability: its donor-response model adds only marginal predictive lift over simple arm means, and its counterfactual forecasts depend on historical US direct-mail data. See §3.

**Two correctness defects found in the deployed intake surface should be fixed before any judge-facing demo regardless of the enhancement choice:** the inverted 30-day advisory label (§6.1) and the HTTP 400 portrait selection (§6.2). Neither affects money/ledger safeguards. No production change was made in Phase 6A.

## 2. Experiment A — intelligent sponsor campaign planning

**Purpose:** forecast expected donor contributions, sponsor pool utilisation, funding shortfall and uncertainty; compare direct grants vs capped matching and consent reversion.

**Data & protocol:** Karlan & List (2007) `AER merged.dta` (50,083 randomised direct-mail donors; CC0) and the frozen `karlan_splits.parquet` (dev 40,066; previously frozen holdout 10,017). All fitting/selection on **dev only**; holdout used once for locked evaluation, no tuning. Reuses `get_safe_karlan_features` (pre-treatment RFM only; no sensitive/post-treatment fields).

**Models & baselines:**
- Candidate: two-part donor model — logistic P(give) + Ridge conditional amount on safe RFM features, per arm (control, fixed 1:1).
- Baselines: dev arm mean gift (constant per donor), and naive overall dev mean.
- Planner: 2,000-draw Monte Carlo on 1,000 sampled holdout profiles (features only); pool $800, cap $50/gift, 1:1, target $1,500; strategies: direct grant; capped match unused-retained; capped match with consent reversion.

**Results — validation (dev OOF → locked holdout):**

| Metric | Control | Fixed 1:1 |
|---|---:|---:|
| Dev OOF give AUROC | 0.732 | 0.676 |
| Dev expected-amount MAE (candidate vs arm-mean baseline) | 1.578 vs 1.598 | 1.873 vs 1.893 |
| Holdout give AUROC | 0.698 | 0.727 |
| Holdout expected-amount MAE (candidate vs arm mean) | 1.561 vs 1.597 | 1.666 vs 1.744 |
| Holdout predicted vs observed per 1,000 (arm mean baseline) | $799 vs $812 ($814) | **$917 vs $818** ($966) |

**Planner example (candidate model; 1,000 donors; 95% MC intervals):** direct grant $1,576 [$1,176, $2,074], shortfall prob 41.3%; capped match retained $1,578 [$846, $2,313], utilisation 81.0%, shortfall prob 42.6%, expected shortfall $123; capped match + consent reversion $1,730 [$1,268, $2,335], shortfall prob **20.3%**, expected reversion $152. (Baseline arm means: $1,611 / $1,603 / $1,761; shortfall 35.4% / 41.7% / 19.8%.)

**What it would change:** pool size, per-gift cap and especially the **unused-funds consent decision** (shortfall risk halves when unused funds revert). **Weaknesses:** donor-level ML adds ~1–5% expected-amount MAE improvement over arm means; holdout 1:1 forecast over-predicts by ~12% (and baseline by ~18%); intervals are wide; 2005 US direct-mail ≠ Malaysian online donors; no local validation. A planner built on this would have to be framed as an **external historical scenario calculator**, not a Malaysian forecast.

## 3. Experiment B — care runway and fundraising target planning

**Purpose:** properly validated adoption-duration and competing-outcome models combined with operator-supplied care costs, to inform a fundraising target/runway.

**Data & protocol:** City of Austin Animal Center public-domain intakes/outcomes (2013–2025); reuses `aifurgood.austin_validation._construct_episodes`. Protocol mirrors the Phase 2B Austin freeze: fit **intake year < 2020**; evaluate **2021–2022 forward** (22,508 complete-84-day episodes) and **unseen animals** (21,619); **2023–2025 previously frozen holdout excluded and not used**. Horizon: 12 weekly bins = 84 days; events after day 84 are censored (not counted as events).

**Model:** discrete-time weekly multiclass competing-risks LightGBM (classes: no event, Adoption, Transfer, Return-to-owner, Euthanasia/Died/Other; 120 trees, 15 leaves, lr 0.06, min child 200, seed 42) on intake features (species, log age, age missing, mixed, breed missing, neutered at intake, has name, top intake types/conditions, week). **Baselines:** empirical Aalen–Johansen weekly hazards overall and by species × age band, from the fit cohort.

**Validation (forward 2021–2022; unseen animals nearly identical):**

| Horizon / outcome | Model Brier | Model AUROC | Species×age baseline Brier / AUROC |
|---|---:|---:|---:|
| Adoption by 7 d | 0.1173 | 0.7773 | 0.1347 / 0.5966 |
| Adoption by 28 d | 0.1866 | 0.7800 | 0.2364 / 0.5905 |
| Adoption by 56 d | 0.1992 | 0.7696 | 0.2564 / 0.5747 |
| Adoption by 84 d | **0.2008** | **0.7605** | 0.2557 / 0.5779 |
| Other exit by 84 d | 0.1962 | 0.7516 | 0.2541 / 0.5524 |

Unseen animals—adoption 84 d: model 0.2012 / 0.7589 vs baseline 0.2570 / 0.5701. Overall baseline (one curve for all): 0.2625 / 0.5000.

**Competing-outcome calibration at 84 d (forward; observed vs model vs baseline):** Adoption 54.0 / 47.7 / 43.4%; Transfer 24.8 / 27.1 / 31.4%; Return-to-owner 11.5 / 15.3 / 16.5%; Euthanasia/Died/Other 3.2 / 3.7 / 3.9%; Still in care 6.4 / 6.2 / 4.8%. Adoption is **under-predicted by 6.3 pp**; per-species 84 d: Dog predicted 46.5% vs observed 50.3% (AUROC 0.716), Cat 49.3% vs 58.9% (AUROC 0.810).

**Duration check:** observed mean restricted days in care through day 84 = **19.96**; model mean **23.20** (baseline 19.86); per-episode MAE model **18.15** vs baseline 18.66. Model over-predicts mean days by ~3.2 days; use intervals, not point guarantees.

**Representative operator outputs (illustrative daily cost RM 25/day; not Malaysian cost evidence):**

| Profile (illustrative) | Adopted by 28/56/84 d | Expected days in care | Baseline days | Median / 80th pct days to exit | Expected cost | 80th-pct buffer target |
|---|---:|---:|---:|---:|---:|---:|
| Young adult dog, mixed, stray, Normal, 30 mo | 30.1 / 36.9 / 40.1% | 21.5 | 19.4 | 7 / 35 d | RM 539 | RM 875 |
| Juvenile cat, mixed, stray, Normal, 8 mo | 43.2 / 55.7 / 60.3% | 24.5 | 16.7 | 14 / 42 d | RM 611 | RM 1,050 |
| Senior dog, mixed, injured, 96 mo | 15.9 / 23.7 / 28.2% | 27.0 | 16.7 | 14 / 49 d | RM 675 | RM 1,225 |

**What it would change:** the operator gets a **defensible starting fundraising target** for a need (expected care cost + stated buffer) and a view of competing outcomes, instead of a guess; the species-age baseline would under-budget the examples (16.7 vs 24.5–27.0 days) and miss the different risk profile. The operator can accept/edit the target; **it never sets eligibility, priority, ranking or automatic funding**. **Weaknesses:** Austin municipal shelter ≠ Malaysian rescue; adoption timing/overall levels are only moderately calibrated; subgroup example shows RTO over-prediction (30.7% vs 20.8%) and adoption under-prediction (43.2% vs 49.1%); 2021–2022 was visible to earlier development fits (no prospectively untouched test); 2023–2025 excluded; duration point predictions carry bias. Must be labelled a planning estimate with uncertainty and operator-supplied costs.

## 4. Does the intelligence change a meaningful user decision?

| Test | Candidate A — sponsor planner | Candidate B — care runway planner |
|---|---|---|
| User decision changed | Sponsor chooses pool size, per-gift cap, and **consent-to-reversion**; planner quantifies utilisation/shortfall/reversion trade-offs | Operator sets a **fundraising target / care-cost buffer** for a need; sees competing outcomes and uncertainty; target can be accepted/edited |
| Is it more than an advisory score? | Partly — the scenario/uncertainty table is the value; the donor ML itself changes predictions little vs arm means | Yes — directly proposes a concrete target/cost buffer used in the need form; outcome probabilities explain the target |
| Measured improvement over simple baseline | Expected-amount MAE improvement ~1–5%; holdout 1:1 aggregate forecast worse than observed | Adoption 84 d Brier −21.5% relative, AUROC +0.18 vs species×age; consistent unseen; other-exit AUROC 0.75 vs 0.55 |
| Uncertainty communicated | 95% Monte Carlo intervals; wide; model-fold/baseline comparison | CIF-based probabilities, medians/80th percentiles, expected days; calibration biases disclosed |
| Would a judge see ML doing real work? | Weaker: planner could be approximated with simple historical arm averages | Stronger: multi-state competing-risks model materially beats baselines and feeds the target decision |

## 5. Comparison against official rubric, usability, cost, licensing and effort

| Criterion | A — sponsor campaign planning | B — care runway & target planning | Edge |
|---|---|---|---|
| **Data Science & Modeling (30%)** | Two-part logistic/Ridge donor model + Monte Carlo; dev OOF and locked holdout; but marginal lift over arm means; aggregate match forecast over-predicts; 2005 US direct mail transportability severe | Discrete-time weekly competing-risks LightGBM; large, consistent gains vs Aalen–Johansen species×age baseline at 7/28/56/84 d; competing CIF calibration documented; duration bias disclosed | **B** |
| **Impact & Viability (30%)** | Directly quantifies sponsor pool/cap/consent trade-offs; shortfall probability 42.6% → 20.3% with reversion in example; but forecasts rest on non-local donor behaviour | Directly improves the operator's target/runway decision; expected vs baseline targets differ materially (e.g., RM 539/611/675 expected; RM 875/1,050/1,225 buffers); does not alter funds/rules | **B (slightly)** |
| **Functionality & UX (20%)** | Sponsor scenario panel; several inputs/outputs; risk of over-complexity/false precision | Operator panel inside need form: profile + daily cost + coverage choice → suggested target + outcome summary; one-click apply/edit; moderate | **B (slightly)** |
| **Operating Cost & Margin (10%)** | Pure-Python/JS simulation for 1,000×2,000 draws would be heavy server-side; could precompute/approx; no paid API | Pure-Python exported tree ensemble per profile (~12 weeks × model); low cost, cacheable; no paid API; model artifact larger (~MB-class) than advisory | **B** |
| **Writeup & Video (10%)** | Compelling consent-reversion story; validation caveats substantial | Strong evidence table; clear target/runway story; honest calibration limits | Tie |
| **Licensing** | Karlan–List CC0; derived coefficients/residual pools permissible; no restricted data | City of Austin public domain; model export MIT-compatible; no restricted data | Tie |
| **Implementation effort** | ~2–4 developer-days: embed parameters/residual pools, planner UI, uncertainty copy, tests | ~2–4 developer-days: export multiclass trees to pure-Python artifact + cache; operator target UI + labels; tests; no schema change | Tie (B slightly more model export work) |
| **Transportability** | Severe: 2005 US direct-mail donors; no Malaysian online-donor evidence | Severe: one US municipal shelter; competing exits differ; no Malaysian evidence; but reused existing Austin governance and explicit limitations | Tie (both need local pilot) |
| **Risk / safeguards** | Must avoid donor targeting and false precision; purely planning, no money logic change | Must avoid implying adoption prediction or guaranteeing cost; operator-editable target only, never funding/eligibility | Tie |

**Conclusion:** B is the stronger fit for the rubric's “ML solves a real part of the product” emphasis and has materially better validated performance; A's useful insight is mostly the already-implemented **consent-reversion** scenario, while its donor model adds limited predictive value and carries the weakest transportability story.

## 6. Bug investigations and regression tests

### 6.1 Inverted 30-day adoption-outcome label in the deployed intake UI — **confirmed**

- **Artifact semantics:** `austin_advisory_adoption_30d.json` objective = “no recorded adoption at the City of Austin Animal Center within 30 days of intake”; label definition: “label=1 when no adoption is recorded inside the 30-day window…”. `AdoptionOutcomeComparator.score` returns `comparator_probability` = **P(no adoption ≤30 days)** (calibrated on 2020 prevalence ~0.698).
- **What the UI does:** `src/pawdividend/static/app.js` line 846 sets `pct = Math.round(Number(adv.comparator_probability) * 100)` and line 847 displays it as “about `${pct}`% **adopted** within 30 days”. That is the complement of the true adoption probability.
- **Quantified examples:** Dog 30 mo (Harimau-like): p_nonadoption **0.7544** → UI shows **75% adopted**, correct adoption ≈ **24.6%** (error ~50 pp); Dog 24 mo: 0.7051 → 71% vs 29.5%; Cat 8 mo: 0.4918 → 49% vs 50.8%; Cat 54 mo: 0.7404 → 74% vs 26.0%.
- **Band label:** thresholds (lower < 0.5779, higher ≥ 0.8335) describe non-adoption probability; “Lower than typical” means lower non-adoption (more adoptable), so the current “Lower than typical — about X% adopted” wording is also directionally ambiguous.
- **Why existing tests missed it:** `tests/test_phase2c_advisory.py` asserts bounds, determinism, abstention, and that `band_label` does not say “probability of adoption”; it never checks the UI percent direction.
- **Regression test added:** `tests/test_phase6a_investigations.py` includes a passing artifact-semantics test and a **strict xfail** test expressing the corrected UI behaviour (it fails now; it will XPASS when a production fix lands, prompting marker removal).
- **Recommended fix (not applied):** either display “about X% **not** adopted within 30 days” from `comparator_probability`, or display `1 - comparator_probability` as “adopted within 30 days”; align band wording; add a UI regression test. Severity: user-facing misinterpretation of the only deployed AI score; **not** a money/ledger defect (advisory never affects eligibility/funding/ranking).

### 6.2 HTTP 400 portrait-selection observation — **confirmed and root-caused**

- **Live probe (2026-12-18, fresh contexts, deployed `66a73a1`):** selecting `pet_01_bintang.png`, `pet_04_kuih.png`, or `pet_09_teko.png` then POST `/api/rescuer/animals` → **HTTP 400 `{"detail":"Select a bundled synthetic portrait."}`** for all three; selecting **No photo** (`null`) → **HTTP 200** and profile created. Evidence: `artifacts/public/phase6a_live_portrait_probe.json`.
- **Local vs Worker:** locally `ALLOWED_IMAGES` has **16 entries** (`src/pawdividend/static/demo_images/*.png` exist); `deploy/cloudflare/pawdividend/static/demo_images` does **not** exist; `dist/static/demo_images` exists with 16 files served by the `ASSETS` binding (`wrangler.jsonc assets.directory ../../dist`). `scripts/41_stage_cloudflare_worker.py` copies only `*.py` and generates `advisory_artifact.py` for the model JSON; it does not bundle a demo-image allowlist.
- **Root cause:** `app.py` lines 149-152 build `ALLOWED_IMAGES` with `DEMO_IMAGES_DIR.glob('pet_*.png')` at import time. In the Cloudflare Python Worker the static assets are served via the ASSETS binding, not present on the Python filesystem, so the glob returns an empty set and **every non-null `image_filename` fails validation**. The no-photo path bypasses the check and works.
- **Impact:** creating a profile with a bundled portrait is broken on the deployed worker; the no-photo path works; video capture used the genuine no-photo path; no money/ledger/security impact.
- **Recommended fix (not applied):** replace the filesystem glob with a static bundled filename allowlist/manifest (or bundle demo images with the Worker), and add a Worker-runtime regression test. No production change made in Phase 6A.

## 7. Reproducibility and artefacts

| Artefact | Path | Notes |
|---|---|---|
| Sponsor planning script | `scripts/49_phase6a_sponsor_planning.py` | 0.4 s; dev-only fit, locked holdout once, 2,000-draw planner; no paid API |
| Care runway script | `scripts/50_phase6a_care_runway.py` | ~33 s; reuses `austin_validation._construct_episodes`; 2023–25 excluded |
| Bug investigation script | `scripts/51_phase6a_investigations.py` | Confirms label inversion and Worker portrait root cause; no network payment |
| Sponsor results | `artifacts/public/phase6a_sponsor_planning.json` | Includes dev metrics, locked holdout, planner examples, limitations |
| Care runway results | `artifacts/public/phase6a_care_runway.json` | Includes fit/evals, competing calibration, examples, profile subgroup sanity |
| Bug investigation evidence | `artifacts/public/phase6a_investigations.json`, `artifacts/public/phase6a_live_portrait_probe.json` | Live probe is recorded evidence; no production change |
| Regression test | `tests/test_phase6a_investigations.py` | 1 pass + 1 strict xfail (known label defect) |
| Rubric evidence | `research/competition-official/authoritative-rubric-2026-12-18.{html,md}` | Authoritative organizer page, retrieved 2026-12-18 |
| Representative examples | `reports/phase-6a-representative-outputs.md` | Human-readable tables |

**Reproduce:** `PYTHONPATH=src .venv/bin/python scripts/49_phase6a_sponsor_planning.py`; `.venv/bin/python scripts/50_phase6a_care_runway.py`; `PYTHONPATH=src .venv/bin/python scripts/51_phase6a_investigations.py`; `.venv/bin/python -m pytest -q tests/test_phase6a_investigations.py`.

**Protocol discipline:** Phase 6A did not use the previously frozen 2023–2025 Austin holdout; Austin 2021–2022 evaluation was used for evaluation only, not tuning; Karlan–List holdout was used once for locked evaluation after dev-only fitting; no model/hyperparameter selection used holdout results. 2021–2022 was visible to earlier development fits (prior limitation) and is not a prospectively untouched external test.

## 8. Constraints held

- Production application, deployment and financial safeguards unchanged; repository private; no deploy; no redesign.
- No paid runtime APIs, no new accounts/subscriptions, no new expenses; all Phase 6A experiments ran locally on existing data/infrastructure.
- No manufactured Malaysian fundraising evidence: both experiments state their non-Malaysian transportability limits and never claim local validation.
- Operator-supplied costs (RM 25/day) are labelled illustrative; estimates are not guarantees.

## 9. Owner decisions at the Phase 6A gate

1. **Select the enhancement:** recommend **B — care runway & fundraising target planning**; alternatives: A, neither, or more research. No implementation begins in Phase 6A.
2. **Approve prerequisite correctness fixes** (small, separate from enhancement): advisory label direction + band wording; Worker-bundled portrait allowlist; add tests. These fix user-facing defects already identified in the deployed intake surface.
3. **If B is approved, authorise Phase 6B scope:** export the discrete-time competing-risks model to a pure-Python artifact with a model card; add an operator “care runway & target” planner inside the need-submission flow (operator edits/accepts target; no eligibility/ranking/funding rule change); label clearly “planning estimate from Austin, TX public-domain data — not a Malaysian prediction; operator-supplied cost”; add tests and a demo scenario. Estimate ~2–4 developer-days; no paid runtime API; negligible inference cost.
4. **If A is preferred**, scope it as an external historical scenario calculator with explicit assumptions; do not claim donor forecasting for Malaysia; implement only with owner approval.
5. Keep competition requirement verification (saved official Kaggle pages) as a separate outstanding submission gate.

**Stopped at the Phase 6A mechanism selection gate.**
