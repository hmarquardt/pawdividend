# Phase 0B Scientific Decision Gate & Mechanism Recommendation

**Project:** PetFinder.my AI Fur Good  
**Date:** 2026-12-17  
**Gate Rule:** Follow the empirical evidence, not the initial `PawDividend` or ML-personalized donor-match assumptions. Stop strictly at architecture/mechanism selection; no production application code or external deployment is authorized without Phase 1 approval.

---

## 1. Decision Summary

| Role | Mechanism | Core Thesis | Why Evidence Supports / Constrains It |
|---|---|---|---|
| **Rejected Original Lead** | **Original Mechanism A** (Donor-level ML personalized match ratios) | Predict individual donor uplift $\tau(x)$ to vary `1:1`/`2:1`/`3:1` offers | **Inconclusive comparison (`EXP-008`, estimated):** Under `~2%` conversion and heavy-tailed donations, **no** learned AIPW or RFM policy significantly beats simple uniform `1:1` matching (Holm-Bonferroni `p=1.0` across all candidates on `n=10,017` holdout). |
| **LEAD RECOMMENDATION** | **Refined Mechanism A': Need-Weighted Capped `1:1` Match & Automatic-Reversion Engine** | Direct sponsor pools via calibrated adoption-risk & attention-gap ML (`H1`/`H2`/`H3`) + Pareto need-weighted allocation (`H5`) + atomic integer-cent `1:1` matching & automatic unused-pool reversion (`H4`/`EXP-009`)—with **zero donor-targeting ML** | **Follows every supported empirical thread:** Places lightweight ONNX+LightGBM ML (`QWK=0.4150`, `Class-4 AUROC=0.7746`, `RMSE=18.19`) strictly on *animal need/attention imbalance*, uses `EXP-009` economic math (unspent match pools must revert to rescues to outperform a direct grant), enforces `EXP-011` `0`-overspend WAL invariants, and runs at `~5.8 ms` / `$1.01` per 1k MAU (`EXP-012`). |
| **Not Selected** | **Mechanism B** (Verified useful engagement) | Sponsor pays per verified accessibility edit or educational action | Requires costly anti-bot/fraud moderation (`EXP-011` shows duplicate/abuse pressure), has unverified sponsor ROI, and differentiates poorly against `GreaterGood` / `WoofTrax`. |
| **FALLBACK RECOMMENDATION** | **Mechanism C: Lightweight Adoption-Readiness & Visibility Audit Utility with Disclosed Rescue Share** | Standalone `<12.5 MB` local/edge pet-profile & photo-visibility diagnostic tool with transparent disclosed rescue-share pricing | Fully decoupled from donor matching elasticity (`H4` risk) and leverages validated `H1`/`H2`/`H3`+`H6` ONNX/LightGBM models locally without sending data to LLMs; held as fallback because user willingness-to-pay (`WTP`) is unverified (`Not testable with available data`). |

---

## 2. Hypothesis Verdicts & Strongest Defensible Claims

Full statistical detail and confidence intervals appear in [hypothesis-register.md](file:///Users/hmarquardt/aifurgood/research/hypothesis-register.md).

| Hypothesis | Verdict | Supporting Exp | Primary Uncertainty / Limitation | Strongest Defensible Claim |
|---|---|---|---|---|
| **H1** | **Supported** | `EXP-001`–`004` | `AdoptionSpeed==4` is 100d right-censored; `RescuerID` cannot be used directly at test time; TF-IDF missed `+0.02` text gate (`+0.0087`) | Pre-outcome pet traits + media embeddings rank historical adoption difficulty strongly above baselines on unseen rescuer groups (`A6 QWK=0.4150 [0.3658, 0.4664]`, `AUROC4=0.7746`; static `A1 QWK=0.3200`, `AUROC4=0.7281`), directionally corroborated on `163,853` Austin episodes (`2023–2025 30d AUROC=0.8149`). |
| **H2** | **Supported** (vision) / **Unsupported** (12 flags) | `EXP-005`, `EXP-006` | Near-duplicate noise (`9–13` pts); Pawpularity reflects page views, not donor revenue | Frozen `ConvNeXt-Tiny` / `MobileNetV3` embeddings pass the `<19.09` gate (`RMSE=18.1927 [17.4860, 18.8901]`, `rho=0.4341`; 400px `18.1862`), while the 12 photo-composition flags fail (`20.7557` vs `20.7307` constant mean). |
| **H3** | **Partially supported** | `EXP-007-linkage`, `EXP-007` | Linked Cohort B has severe selection bias (`SMD=+0.3455`, `43.85%` vs `27.99%` Class 4) & unknown temporal order | Validated overlap (`2,207` Tiers 1–3 pairs) confirms observed Pawpularity negatively associates with prolonged stay (`Cohort B adj OR=0.7645`, `p=1.07e-5`); leak-free $\hat{p}(x)$ lifts static `QWK` from `0.3304` to `0.3696` (`n=2,653`), usable only as a non-causal attention-gap indicator. |
| **H4** | **Inconclusive** / **Unsupported** for ML targeting | `EXP-008`, `EXP-009` | 2005 US direct-mail context (`~2%` base rate, MDE `1.015 pp`); heavy-tailed gifts | Cross-fitted AIPW on untouched holdout (`n=10,017`) found no reliable improvement from personalized donor ratios over uniform `1:1` (all Holm `p=1.0`); economically (`estimated`), matching beats a direct grant (`$1,657.24/1k`) **only** when unspent reserves revert (`$1,694.38–$1,731.47/1k`), not if sponsor-retained (`$1,155.82/1k`). |
| **H5** | **Partially supported** (`Supported` synthetic; donor elasticity **Not testable**) | `EXP-010`, `EXP-011` | Synthetic care-cost distributions (`sigma=0–0.4`); unmeasured donor preference shift toward high-need pets | At 40% budget (`synthetic`), `hybrid_pareto_lam_0.50` lifts high-risk coverage from `17.66%` (popularity) to `97.57%`, lowers rescuer Gini (`0.7439` vs `0.7982`), and enforces `0` overspend / `0` dup credits across 16-thread stress (`EXP-011`). |
| **H6** | **Supported** (local) / **Estimated** (cloud $) | `EXP-012` | Cloud pricing excludes egress/WAF and assumes cached listing embeddings | Measured local `11.33 MB` ONNX (`5.816 ms` p50) + `1.156 MB` LightGBM (`0.040 ms`) + SQLite WAL runs at `9,508.8 RPS` (`679.05 MB` RSS), with `estimated` hosting of `$1.01`/`$2.58`/`$16.25` per 1k/10k/100k MAU and zero external LLM egress. |

---

## 3. Nine-Dimension Evaluation of Candidate Mechanisms

| Evaluation Criterion | Original Mechanism A (ML Donor Targeting) | **Refined Mechanism A' (Lead): Need-Weighted Capped `1:1` Match + Reversion** | Mechanism B (Verified Useful Engagement) | **Mechanism C (Fallback): Readiness & Visibility Utility w/ Disclosed Share** |
|---|---|---|---|---|
| **1. Data science & modeling** | **Weak:** Relies on `H4` uplift heterogeneity that failed empirical testing (`p=1.0` vs `1:1`). | **Strong:** Uses `H1`/`H2`/`H3` where signal is validated (`QWK=0.4150`, `RMSE=18.19`) to compute animal risk & attention gaps, plus Pareto constrained knapsack (`H5`), **without** speculative donor uplift. | **Moderate:** Minimal genuine ML need; task quality checks risk relying on trivial heuristics (`flags_12` failed). | **Strong:** Direct consumer of `H1`/`H2`/`H3` calibrated difficulty/attention gap outputs on individual listings (`A6` / `A7`). |
| **2. Impact & viability** | Uncertain ROI; risks wasting sponsor money if unspent match caps stay with sponsors (`EXP-009`). | **High equity potential:** `EXP-010` shows `+452%` relative high-risk coverage vs popularity bias; `EXP-009` guarantees sponsor dollars reach rescues via automatic pool reversion. Live donor elasticity remains unverified until pilot. | Low–Medium: Sponsor acquisition for task-bounties is difficult without pre-existing ad networks. | Medium: Useful to shelters/adopters immediately, but paid rescue-share revenue lacks empirical `WTP` evidence. |
| **3. Functionality & UX** | Confusing differential offers ("why does he get 3:1 and I get 1:1?"). | **Transparent & intuitive:** Every eligible donor sees the same simple capped `1:1` (or no-match) rule while sponsor caps automatically steer support toward overlooked, high-need animals. | High friction for verification steps and moderator/quiz UX loops. | Clean diagnostic checklist ("upload photo -> local visibility & care-readiness audit + optional rescue checkout"). |
| **4. Operating costs & margins** | Low model cost, higher A/B & telemetry burden. | **`$1.01/mo` per 1k MAU (`estimated`, `EXP-012`)**, `12.5 MB` ONNX+LightGBM runtime, zero LLM API fees, high margin for Main + Low-Cost Deployment category. | Highest support cost due to bot/spam triage & dispute moderation. | **`~$1.01/mo` per 1k MAU (`estimated`)**, optional static/client ONNX execution; minimal server ledger complexity. |
| **5. Demonstration potential** | Hard to demo noisy causal uplift meaningfully in a 3-minute video. | **High clarity:** Compelling side-by-side Pareto dashboard (popularity bias vs `97.57%` underserved coverage), live integer-cent cap meter, reversion guarantee, and synthetic sandbox checkout. | Repetitive task verification flows are unexciting in short demos. | Good interactive UX demo ("before/after listing readiness scorecard"), though less differentiating economically. |
| **6. Differentiation vs competitors** | Generic matching widget; weak claim without uplift lift. | **Clear gap:** Unlike `Waggle` (vet bills) and `CUDDLY` (generic rescue wishlists skewed to popular animals), explicitly counters popularity skew using audited `H1`/`H3` metrics + guaranteed reversion. | Weak: Overlaps `WoofTrax` and `GreaterGood` established sponsor networks. | Partial overlap with shelter SaaS helpers; paid B2C adoption-tool demand unproved. |
| **7. Implementation effort** | High risk (telemetry, uplift retraining, cold-start fallbacks). | **Lean & tractable:** Deterministic batch risk scorer (ONNX + LightGBM) + knapsack allocator + SQLite WAL/PostgreSQL integer-cent ledger (`EXP-011` prototype verified). | High (anti-fraud, captcha/rate-limiting, reward payout moderation). | Low backend effort; UI polish + payment mockups needed for Paid Digital Feature category. |
| **8. Evidence quality** | **No reliable advantage on the Karlan & List holdout (`EXP-008`).** | **Highest alignment:** Grounded in `observed` PetFinder/Austin/M2 benchmarks, `estimated` Karlan `EXP-009` reversion economics, and `synthetic` `EXP-010`/`011` proofs—zero unverified donor-ML claims. | Weak (no crowdwork/ad-conversion dataset acquired in Phase 0B). | Mixed (`H1`/`H2` strong `observed`; pricing/sales `Not testable with available data`). |
| **9. Compliance & deployment feasibility** | Sensitive-feature compliance risk if user covariates sneak into matching. | **Clean:** Avoids all donor targeting/PII; trained weights legal/OSI compatibility check (`ConvNeXt`/PyTorch vs `MobileNetV3`/Apache/BSD) straightforward for ONNX; demo uses synthetic profiles. | Must avoid prohibited CAPTCHA/location scraping/incentivized fake reviews. | Clean if restricted data stays local/Kaggle and demo uses synthetic/CC0 shelter photos. |

---

## 4. Competition Rubric Alignment (100-Point Scale, `0–4` Weighting)

Per [AI Fur Good - Phase 0 Research Dossier.md](file:///Users/hmarquardt/aifurgood/doc/AI%20Fur%20Good%20-%20Phase%200%20Research%20Dossier.md), evaluation weights total `100` points across 5 dimensions (each `0–4` quality multiplier): **Modeling (30)**, **Impact & Viability (30)**, **Functionality & UX (20)**, **Cost & Margin (10)**, and **Write-up/Video (10)**. Below, **Experimentally Supported Evidence** is explicitly separated from **Subjective / Unverified Projections** to prevent self-deception.

| Mechanism | Modeling (30) | Impact & Viability (30) | Functionality & UX (20) | Cost & Margin (10) | Write-up / Video (10) | Indicative Total (`/100`) | Target Categories |
|---|---|---|---|---|---|---|---|
| **Original Mechanism A** (ML Donor Targeting) | **Exp:** Strong `H1`/`H2` (`3/4`); **Prototype decision on `H4`:** no reliable uplift estimate (`-2` penalty -> `~1.5/4` -> `11.3`) | `~1.5/4` (`11.3`) — fails to beat `1:1` or direct grant cleanly | `~2.5/4` (`12.5`) | `~3.5/4` (`8.8`) | `~2.0/4` (`5.0`) — awkward negative uplift story | **`48.9`** (Disqualified by `EXP-008`) | — |
| **Refined Mechanism A' (LEAD)** | **Exp:** `3.5/4` (`26.3`) — validated multimodal `A6` (`QWK=0.415`), `EXP-005`/`007` (`18.19`), Austin external survival (`0.815`), Pareto frontier (`EXP-010`) + **inconclusive historical evidence for donor personalization** | **Exp:** `2.0/4` base (`EXP-009` reversion proof + `EXP-010` 97.6% risk coverage); **Subj:** `+0.5–1.0` depending on live sponsor/donor narrative -> **`2.5–3.0/4` (`18.8–22.5`)** | **Subj:** **`3.0/4` (`15.0`)** — simple capped `1:1`, explainable attention-gap badges, zero-overspend cap gauge verified in `EXP-011` | **Exp:** **`3.75/4` (`9.4`)** — `12.5 MB` ONNX+LGBM, `5.8 ms` p50, `9,508.8 RPS`, `$1.01/1k MAU` (`EXP-012`) | **Subj:** **`3.25/4` (`8.1`)** — cohesive narrative grounded in negative-result discipline | **`77.6 – 81.3`** | **Main Prize + Low-Cost Deployment** ($5k) |
| **Mechanism B** (Verified Engagement) | `1.5/4` (`11.3`) — underutilizes validated ML | `~1.5–2.0/4` (`11.3–15.0`) — bot risk & uncertain sponsor pay-per-action ROI | `~2.0/4` (`10.0`) | `~2.0/4` (`5.0`) — moderation cost | `~2.0/4` (`5.0`) | **`42.6 – 46.3`** | Verified Community Activity |
| **Mechanism C (FALLBACK)** | **Exp:** **`3.5/4` (`26.3`)** — full `H1`/`H2`/`H3` single-listing audit pipeline | **Exp:** `1.0/4` (no `WTP` data); **Subj:** `+1.0` utility value -> **`2.0/4` (`15.0`)** | **Subj:** **`3.0/4` (`15.0`)** | **Exp:** **`3.75/4` (`9.4`)** | **Subj:** **`2.5/4` (`6.3`)** | **`72.0`** | Paid Digital Feature ($5k) / Low-Cost |

### Why One Focused Mechanism Beats a Multi-Feature Mega-App
Combining Mechanisms A', B, and C into a three-headed platform would dilute engineering focus, inflate attack surfaces (fake task verification in B + checkout fraud in C + sponsor cap contention in A'), worsen Cost & Margin scoring, and muddle the 3-minute shortlisting video. Committing strictly to **Refined Mechanism A'** focuses 100% of UX and engineering on **Main Prize + Low-Cost Deployment**, while keeping **Mechanism C** modular via the same ONNX/LightGBM scoring core should sandbox user feedback uncover sponsor-onboarding bottlenecks.

---

## 5. Recommended Phase 1 Execution Plan (Subject to Owner Approval)

Phase 0B stops here at the scientific decision gate. Upon explicit authorization to enter **Phase 1 (Sandbox Prototype & Reproducible Submission Architecture)**, execute the following sequence while maintaining all licensing, privacy, and compliance boundaries:

1. **Governance & Model Licensing Gate (Pre-Code):**
   - Confirm exact upstream licenses of frozen vision backbones (`torchvision` `MobileNetV3-Large` / `ConvNeXt-Tiny` IMAGENET weights—all BSD-3/MIT code, check weight redistribution terms before publishing any `.onnx` artifact alongside OSI code).
   - Prepare strictly **synthetic / CC0 / independently licensable demo pet profiles and images** (never publish raw PetFinder JPEGs, `PetID`s, `RescuerID`s, or listing descriptions in the public repo or live demo).
2. **Modular Scoring & Allocation Core (`src/` refactor, zero external LLM dependency):**
   - Package the offline/cached ONNX visual scorer + LightGBM ordinal calibration (`A6` / transfer-safe $\hat{p}(x)$) with explicit uncertainty intervals and domain-alignment (`400 px`).
   - Package the deterministic `hybrid_pareto` allocator (`lam=0.50` default slider configurable on the frontier) implementing integer minor-unit (`sen`/`cents`) budgets and hard per-rescuer/per-animal caps.
3. **Authoritative Server Ledger & Automatic Reversion Engine (Sandbox Only):**
   - Implement the SQLite WAL / PostgreSQL transactional ledger (`EXP-011`) supporting:
     - Sponsor campaign cap creation in minor units,
     - Uniform capped `1:1` match reservation with idempotency keys and timeout expiry,
     - **Automatic unspent-pool reversion** (`EXP-009`) at campaign close so unclaimed match funds flow directly to highest-need verified rescues (preventing sponsor clawback that destroys matching efficiency),
     - Simulated sandbox payment webhooks (no real funds handled).
4. **Thin Static/Serverless Demo UI & Load/Adversarial Verification:**
   - Single-purpose showcase UI (<1,500-word explanation alignment): (a) Sponsor Pool & Pareto Fairness View (live contrast against popularity skew), (b) Donor Match Sandbox (capped `1:1` or direct-reversion choice with transparent impact ledger), (c) Audit Trail View.
   - Re-run stress/concurrency and PII/restricted-ID leak suites against the live sandbox API.
5. **Kaggle Notebook, Compliance Audit & Submission Package (Target Deadlines: Entry `2027-02-21`, Submission `2027-02-28`):**
   - Produce a clean public reproducible Kaggle research notebook mirroring verified metrics (negative findings included transparently), verify public Git repo contains zero restricted records, record `<= 3 min` walkthrough video, and finalize `<= 1,500`-word technical writeup.

---

## Owner Approval Gate Required Before Phase 1
- **Decision 1:** Approve pivoting Mechanism A to **Refined Mechanism A'** (dropping donor-targeting ML, enforcing capped `1:1` + automatic unspent-pool reversion) as Lead, with **Mechanism C** as Fallback.
- **Decision 2:** Approve starting Phase 1 **sandbox** application scaffolding using synthetic/CC0 demo assets (remaining private locally until public-repo/deployment approval).
- **Decision 3:** Confirm target Kaggle prize strategy (**Main Prize + Low-Cost Deployment** category first).
