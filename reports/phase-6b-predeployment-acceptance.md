# Phase 6B — predeployment acceptance report

**Date:** 2026-12-18 · **Status: STOPPED AT THE PHASE 6B PREDEPLOYMENT ACCEPTANCE GATE.** Implementation and validation only. Nothing deployed; production deployment unchanged; live fundraising locked; repository private; no new paid services or runtime APIs; no Kaggle submission; competitor data untouched.

## 1. What was delivered

### Model and validation (release requirements 1–7)

| Requirement | Delivered | Evidence |
|---|---|---|
| Train release candidate on Austin, Long Beach, Louisville only | Yes — 180,371 episodes / 576,667 weekly rows; equal shelter weights; licences public domain / CC BY 4.0 / PDDL | `artifacts/public/phase6b_release_candidate.json` §training |
| Sonoma/Dallas as external evaluation domains, disclosed as previously examined | Yes — not used for training; explicit disclosure; overlap share after cutoff 20.5% / 9.9%; temporally aligned variant reported | `phase6b_release_candidate.json` §external, artifact `provenance` |
| Compare with five-shelter model and statistical baselines | Yes — five-shelter model, pooled 3-shelter AJ, domain-local AJ (internal + external) | `phase6b_release_candidate.json` §macro_summary |
| Missingness as shelter identifier; reduced common-feature model; robustness | Yes — rule accuracy 1.0; reduced model Brier 0.223 vs 0.174 full; forced-missing robustness table; UI `input_completeness` warning | `artifacts/public/phase6b_ablation_and_temporal.json` |
| Target-specific quantile loss, shortfall, excess, subgroup calibration; distinguish coverage stats | Yes — pinball losses, target-80 vs central-80 coverage reported separately, per-species/shelter calibration | `phase6b_release_candidate.json`, report §5 |
| Temporal alignment of LOSO; no prospective-historical mislabelling | Yes — Phase 6A.1 LOSO had 55.4% Austin / 21.2% Sonoma / 7.4% LB / 8.8% Dallas training after cutoff; aligned variant re-run; report corrects the framing | `phase6b_ablation_and_temporal.json` §leave_one_shelter_out |
| New jurisdictions: planning estimate, conservative scenario, operator overrides, no guaranteed coverage | Yes — metadata/semantics/UI wording; conservative scenario = 90th pct; operator override tested; `input_completeness` warning | `src/pawdividend/care_runway.py`, UI, tests |

### Application implementation (release requirement 8)

- **`src/pawdividend/care_runway.py`** — pure-Python scorer (`CareRunwayPlanner`), strict schema/feature validation, abstention + fallback when artifact/species missing, exported compact trees (336 KB, parity 2.1 × 10⁻⁸ vs LightGBM, 2.38 ms/profile).
- **`POST /api/research/care-runway`** — workspace-session scoped, validates species/age/cost/currency/scenario; returns `simulated_only: true`, `planning_estimate: true`, `funding_coupling: none`, scenario labels, quantiles, targets, input-quality note and disclaimers. Never writes money.
- **Need-form planning panel** (existing visual design; existing classes). Operator supplies daily cost and scenario; output shows adoption probabilities, expected/median/80th/90th-percentile days, expected cost, typical/conservative targets and a clearly labelled planning estimate; the "Use … suggested target" button fills the existing target input, which remains editable. Species pre-fills from the linked animal.
- **Artifact:** `src/pawdividend/models/care_runway_release_v1.json` in the runtime allowlist; Worker staging (`scripts/41`) bundles `care_runway_artifact.py`; `scripts/30` manifest updated.
- **Financial controls and existing behaviour preserved:** no change to ledger, eligibility, matching, reversion, receipts or reconciliation. Planner is separate from `IntelligenceService` and `AdoptionOutcomeComparator`; regression tests confirm reconciliation is unchanged, welfare scores are unchanged and need targets are stored verbatim.

### Confirmed defect fixes

1. **Advisory label inversion (fixed):** `AdoptionOutcomeComparator.score` now also returns `adopted_within_30d_probability` (complement of `comparator_probability`, which is P(no adoption)); band labels say "non-adoption"; UI prints the adoption probability; the Phase 6A strict-xfail test is converted to a passing regression; metadata documents the semantics.
2. **Worker portrait HTTP 400 (fixed):** `BUNDLED_DEMO_PORTRAITS` static tuple in config and `bundled_portrait_allowlist()` in app replace the filesystem glob; `estimate_photo_quality` already tolerates an absent file; a Worker-style regression test (local demo directory absent) creates a profile with `pet_01_bintang.png` → HTTP 200; invalid/traversal filenames remain HTTP 400; a test pins the static list to the 16 files in the repo.

## 2. Verification performed

- `scripts/58_phase6b_release_candidate.py` — 30.4 s: training, export, pure-Python parity, internal chronological + external validation.
- `scripts/59_phase6b_ablations_temporal.py` — 95.8 s: missingness identity, model sensitivity, reduced model, forced-missing robustness, temporal alignment + aligned LOSO.
- `scripts/60_phase6b_planner_examples.py` — representative operator outputs.
- `scripts/30_build_release_artifact.py` + `scripts/31_verify_release_candidate.py` — runtime manifest regenerated with `care_runway` module + planning model; hashes/leak scan verified.
- `tests/test_phase6b_care_runway.py` — 12 tests (artifact provenance/licensing, determinism, target semantics, abstention/fallback, bundled module, endpoint auth/validation, money-invariance, operator-editability, portrait allowlist + Worker simulation, UI wiring, manifest, staging). `tests/test_phase6a_investigations.py` — corrected label regression.
- Full suite results: see §3.

## 3. Results summary

**Final verification:** `pytest -q` → **148 passed** (including Playwright mobile/desktop E2E and the new Phase 6B tests); runtime manifest regenerated (54 runtime files) and `scripts/31_verify_release_candidate.py` passed with 0 errors; browser check confirmed the planner panel renders, applies the suggested target (35000 cents), allows editing (98700) and shows no horizontal overflow or page errors. **Not deployed.**

- **Release candidate internal chronological macro (Austin, Long Beach, Louisville):** adoption 84 d Brier **0.1735**, AUROC **0.8154**, duration MAE **16.89 d**, central-80 coverage **0.912**, target-80 coverage **0.821** (shortfall 17.9%), excess requested **16.95 d**, pinball q80 **6.97** — vs pooled3 AJ baseline 0.2316 / 0.5757 / 21.75 d / 9.47.
- **External (Sonoma + Dallas, previously examined):** Brier 0.2417, AUROC 0.7447; Sonoma strong (0.1225 / 0.863), **Dallas weak (0.3610 / 0.6263; adoption 4.1% vs 39.6% observed, duration bias +18.5 d)** — disclosed, not hidden.
- **Five-shelter model** is slightly stronger externally (0.1537 / 0.8099) only because Sonoma and Dallas are in its training data; it is **not** the release candidate because those sources lack explicit open redistribution/derived-model rights.
- **Reduced common-feature model** (species, neutered, intake type, week): internal Brier 0.2226 / AUROC 0.7004 — materially weaker than full; documented alternative, not recommended as default.
- **Missingness:** rule accuracy 1.0 — the full model partly learns shelter identity from missingness; mitigated with `input_completeness` warning and conservative scenario/override; full model with warning recommended over reduced model (reasoned in report §4).

## 4. Residual risks and explicit limitations

- Model is a US multi-shelter planning prior; no Malaysian validation; Dallas stress test shows calibration can fail badly in a different policy setting.
- Missing inputs materially degrade discrimination (AUROC ≈ 0.51 with only species known).
- Suggested target is not a guaranteed fundraising coverage probability; quantile coverage is empirical, not contractual.
- External evaluation cohorts were already examined in Phase 6A.1 (not untouched holdouts); Phase 6A.1 LOSO numbers are no longer portrayed as prospective.
- Worker staging/Pages assets are not deployed in this phase; portrait and planner fixes are locally verified only.
- `doc/care-runway-model-card.md` documents intended use, limitations and safeguards; judge-facing write-up/notebook updates remain future work if the owner wants the planner included in competition materials.

## 5. Owner decisions at the predeployment acceptance gate

1. **Accept the Phase 6B Care Runway Planner implementation and model artifact** (or request changes: reduced model default, different default scenario, alternative target rounding, etc.).
2. **Decide whether to deploy** the updated application + model artifact (Cloudflare Worker staging + deployment are separate authorised steps; nothing has been deployed in Phase 6B).
3. **Confirm disclosure wording** for the planner (US-shelter planning estimate, not Malaysian prediction, no guaranteed coverage, previously examined external domains).
4. **Decide whether competition write-up/notebook/video should now be updated** to include the Care Runway Planner as the applied ML contribution, and whether the video production (paused at soundtrack selection) resumes.
5. **Keep open items:** Kaggle official-page verification (owner-assisted) remains a separate submission gate; no public repository release; no Kaggle submission.

**Stopped at the Phase 6B predeployment acceptance gate.**
