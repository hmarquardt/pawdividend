# 04 — Research visualization specifications (tied to existing evidence)

Every visual below is generated from **repository evidence artifacts only** — no restricted PetFinder.my records, images, identifiers or descriptions. Numbers are copied from the named artifact/fixture; do not retype them by hand in the edit. Each visual must carry its evidence tag (`Observed` / `Derived` / `Estimated` / `Synthetic`) and its scope caveat.

## Visual language

- **Palette (PawDividend design system):** ink navy `#101b2e` canvas, paper `#f5f2ea` text, emerald `#107a5c` for validated/primary, marigold `#e8a334` for emphasis and the “period”, muted ink `#626c7b`, rule `#d5cfc1`. **Sharp editorial lines, no gradients** (matches `src/pawdividend/static/styles.css`).
- **Type:** Helvetica Neue / Segoe UI / Arial (the app stack); tabular numerals in SFMono / Menlo / Consolas for all figures.
- **Chart hygiene:** always show the baseline; keep zero lines; label units (QWK, AUROC, RMSE, %); never animate bars beyond true value; no 3D, no log tricks, no truncated axes without a mark.
- **Caveat line on every research visual:** one short line, bottom-left, e.g. “Observed historical snapshot · restricted data not shown” or “Synthetic simulation · not measured fundraising”.
- **Do not use:** restricted competition images or text; animal photos that are not project AI-generated fictional portraits; “AI predicts adoption” phrasing; causal arrows between observational charts.

## V-01 — “What the records held” (Scene 2, 0:24–0:32)

- **Purpose:** establish that the research is data-grounded, not opinion.
- **Data / source:** `research/hypothesis-register.md` (H1 n=14,993: dev 11,988 + holdout 3,005; 5,558 Rescuer+image components); H2 n=9,912 images, holdout 1,983; `reports/austin-external-validation-report.md` (163,853 clean Dog+Cat episodes; 94,561 dogs, 69,292 cats; 2013-10-01 to 2025-05-05); `reports/cross-dataset-linkage-report.md` (2,207 validated pairs).
- **Numbers to show:** `14,993` listing records · `9,912` images · `163,853` Austin episodes · `2,207` validated image pairs.
- **Visual:** four editorial stat cards on ink navy; label above each (“Adoption-speed listings”, “Pawpularity images”, “Austin shelter episodes”, “Matched image pairs”); numbers rise with a 0.4 s stagger; source footnote line: `hypothesis-register.md · austin-external-validation-report.md · cross-dataset-linkage-report.md`.
- **Caveat:** “Observed historical records; restricted data not shown.”

## V-02 — “Two signals” (Scene 2, 0:32–0:42)

- **Purpose:** explain what the discovery phase found without overclaiming.
- **Data / source:** `adoption_experiments.json` `models_and_ablations.A6_full_with_emb_lgbm_ordinal.holdout` (`qwk_ordinal` 0.4150, CI [0.3658, 0.4664]; `class4_auroc` 0.7746, CI [0.7486, 0.7979]); `pawpularity_experiments.json` `exp005.models` (`convnext_tiny_ridge` holdout `rmse` 18.1892; `combined_all_ridge` 18.1927 vs `constant_mean` 20.7307).
- **Visual:** two tall columns — “History & traits” and “Photograph” — each with a thin sample chip; a line converges on the centre phrase “how long an animal might wait”. Small sub-caption: “Statistical association, not a forecast for a live Malaysian animal.”
- **Caveat:** “Observed on historical records.”

## V-02b — “Where the data comes from, and what it cannot say” (Scene 2, 0:42–0:50)

- **Purpose:** the honest provenance card; earns trust.
- **Data / source:** `research/external-data-register.md` (City of Austin public domain, `licenseId: PUBLIC_DOMAIN`); `research/phase-2d-competition-verification.md` (competition data restricted; no redistribution); `reports/phase-5a-rubric-review.md` SCI-01 note.
- **Visual:** split card on paper:
  - Left (emerald rule): **City of Austin Animal Center** — public domain · 163,853 clean episodes · 2013–2025.
  - Right (marigold rule): **PetFinder.my competition archives** — restricted · historical snapshots quoted only · no records or images shown.
  - Bottom caution chip: “Austin is a US municipal shelter — not Malaysia.”
  - Fine print: “Phase 0B preprocessing was not strictly isolated; no clean rerun is claimed (SCI-01).”
- **Caveat:** no narration here — this is a breathing-space card.

## V-03 — “Adoption difficulty: what survived” (Scene 3, 0:50–0:58)

- **Purpose:** show the strongest historical modelling result beside its baselines.
- **Data / source:** `artifacts/public/adoption_experiments.json` → `models_and_ablations[*].holdout` (`qwk_ordinal`, `class4_auroc`):
  - `baseline_majority`: QWK 0.0, AUROC 0.5000
  - `baseline_empirical_prior`: QWK 0.0, AUROC 0.5000
  - `A1_static_lgbm_ordinal`: QWK 0.3200, AUROC 0.7281
  - `A3_snapshot_lgbm_ordinal`: QWK 0.3457, AUROC 0.7623
  - `A4_plus_text_lgbm_ordinal`: QWK 0.3544, AUROC 0.7646
  - `A5_plus_vision_meta_lgbm_ordinal`: QWK 0.3865, AUROC 0.7745
  - `A6_full_with_emb_lgbm_ordinal`: **QWK 0.4150** [0.3658, 0.4664], **Class-4 AUROC 0.7746** [0.7486, 0.7979]
  - Holdout n = 3,005 across 5,558 Rescuer+ExactImage components (from `dev_rows`/`holdout_rows` and register).
- **Visual:** ordered horizontal bars for QWK (0–0.5) with A6 highlighted in emerald; small dual-value pill for Class-4 AUROC beside A6; the baselines in muted grey; CI whisker on A6 only. Title strip: “Grouped holdout · unseen rescuer groups”.
- **Caveat:** “Observed historical snapshot · not a Malaysian live probability.”

## V-04 — “Visual engagement signal: what survived” (Scene 3, 0:58–1:06)

- **Purpose:** show the image-signal result honestly next to the constant baseline and the failed handcrafted flags.
- **Data / source:** `artifacts/public/pawpularity_experiments.json` → `exp005.models[*].holdout.rmse` (n=1,983):
  - `constant_mean`: 20.7307
  - `flags_12_ridge`: 20.7557
  - `quality_9_ridge`: 20.6796
  - `mobilenet_v3_ridge`: 18.8781
  - `convnext_tiny_ridge`: 18.1892
  - `convnext_tiny_pca64_lgbm`: 18.0615
  - `combined_all_ridge`: **18.1927** [17.4860, 18.8901], Spearman rho 0.4341
- **Visual:** horizontal bars sorted by model family; the preregistered **19.09 RMSE gate** drawn as a marigold dashed line; caption “Frozen image embeddings clear the gate; handcrafted flags do not.”
- **Caveat:** “Observed · Pawpularity is page-view engagement, not donations.”

## V-05 — “What did not hold” (Scene 3, 1:06–1:14)

- **Purpose:** make the negative result explicit and show the discipline.
- **Data / source:** `pawpularity_experiments.json` (flags 20.7557 vs constant mean 20.7307; Spearman rho -0.0001; gate failed); `linkage_validation.json` / hypothesis register H3 (2,207 pairs; selection SMD +0.3455; clean Cohort B adjusted Class-4 OR 0.7645, p=1.07e-5; unknown temporal order).
- **Visual:** a single bar pair (flags vs mean) with a grey stamp “Failed preregistered gate”; beneath, a thin footnote: “Linked cohort: 43.85% Class 4 vs 27.99% overall — selection bias SMD +0.3455 → diagnostic only, not causal.”
- **Caveat:** “Observed · association, not causation.”

## V-06 — “What changed the design: the donor-targeting null” (Scene 3, 1:14–1:22)

- **Purpose:** the intellectual centre — a negative result that changed the product.
- **Data / source:** `artifacts/public/causal_fundraising.json` and `reports/causal-fundraising-report.md`: holdout n=10,017; all learned/RFM policies vs `fixed_1to1` have Holm-Bonferroni adjusted **p = 1.0**; `fixed_1to1` incremental donor $/1k +$37.15 [−406.21, +512.64]; MDE 1.015 pp at ~2% response.
- **Visual:** dot-and-whisker (95% CI) for 5–6 policies around a vertical zero line; annotate “no learned policy beat fixed 1:1 (all Holm p = 1.0)”; a result stamp “→ donor-targeting ML removed”.
- **Caveat:** “Observed · 2005 US direct mail; not Malaysian online donors.”

## V-06b — “Why reversion is a consent, not a default” (Scene 3, 1:14–1:22)

- **Purpose:** show the economic finding that shaped the product rule.
- **Data / source:** `causal_fundraising.json` → `direct_grant_counterfactuals` (`initial_sponsor_budget_b0_per_1k` 847.19):
  - `direct_grant_no_match.total_to_charity_usd_per_1k`: **1,657.24**
  - `fixed_1to1_match.total_to_charity_usd_per_1k`: **1,694.38**
  - `learned_50pct_cap_unused_reverted_to_grant.total_to_charity_usd_per_1k`: **1,731.47**
  - `learned_50pct_cap_unused_kept_by_sponsor.total_to_charity_usd_per_1k`: **1,155.82**
- **Visual:** four columns sorted; the “retained by sponsor” bar drops in marigold; annotation “estimated counterfactual — depends on reversion, capacity, response and costs”.
- **Caveat:** “Estimated · not an observed fundraising result.”

## V-07 — “Allocation in simulation” (Scene 3, 1:22–1:26)

- **Purpose:** introduce the equity mechanism without implying measured lift.
- **Data / source:** `artifacts/public/allocation_sim.json` → `budget_scenarios.budget_40pct`:
  - `popularity_based`: high-adoption-risk coverage **17.66%**, high-welfare coverage 41.67%, rescuer Gini 0.7982, overspend 0.
  - `hybrid_pareto_lam_0.50`: high-adoption-risk coverage **97.57%**, high-welfare coverage 41.90%, rescuer Gini 0.7439, overspend 0.
- **Visual:** two paired bars — “High-adoption-risk needs covered” — 97.57% emerald vs 17.66% grey; small secondary line: “Gini 0.7439 vs 0.7982 · 0 overspend”.
- **Caveat:** “Synthetic 40% budget · not a measured fundraising lift.”

## V-08 — Advisory comparator (optional notebook insert; available for social clips or a 5-second insert on request)

- **Purpose:** show the deployed AI is validated and bounded.
- **Data / source:** `artifacts/public/phase2c_advisory_model_benchmark.json`; `artifacts/public/phase5a_notebook_validation.json`; existing rendered figures in `artifacts/public/phase5a_notebook_figures/` (`fig1_metrics_bars.png`, `fig2_roc_unseen.png`, `fig3_calibration_species.png`, `fig4_competing_outcomes.png`, `fig5_reversion_allocation.png`).
- **Numbers to show:** LightGBM+Platt unseen **AUROC 0.7372 · Brier 0.2050** (forward 0.7372 / 0.2042); prevalence 0.5000 / 0.2449; age/species 0.4946 / 0.2482; logistic 0.6433 / 0.2322; per-species over-prediction (Cat 0.753 predicted vs 0.624 observed; Dog 0.629 vs 0.593); pure Python 0.038 ms; parity 1.3e-15.
- **Visual:** reuse `fig1_metrics_bars.png` or a clean editorial redraw of the unseen-animal rows; a small callout “Advisory only — never sets eligibility, priority or funding.”
- **Caveat:** “Derived · City of Austin public-domain data · not Malaysian.”

## V-09 — Cost and efficiency (optional insert / social clip / write-up illustration)

- **Purpose:** support the Cost & Margin rubric without loading the film.
- **Data / source:** `efficiency_benchmarks.json` (`projected_hosting_costs.tiers`: lightweight cached $1.01 / $2.58 / $16.25 per month at 1k / 10k / 100k MAU; `vision_onnx_benchmark.ort_cpu_warm_batch1.p50_ms` 5.816; `tabular_and_ledger_benchmark` 0.040 ms LightGBM, 9,508.8 RPS); `phase2c_fundraising_sensitivity.json` (`cost_scenarios.expected`: standalone 137.03, integrated 84.97; gap after 5% allowance 119.03 / 66.97).
- **Visual:** a simple two-line card: “Compute ≈ $1.26/month at 1,000 active users (estimated)” and “Human support: ≈ $137/month standalone (estimated)” — with the honest gap line. No mini-chart needed.
- **Caveat:** “Estimated operating economics · not a forecast.”
