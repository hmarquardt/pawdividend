# Phase 1 Findings Report: PawDividend Sandbox Prototype

**Project:** PetFinder.my AI Fur Good (`PawDividend`)  
**Phase:** 1 — Local Sandbox Prototype, Regulatory Architecture & Validation  
**Date:** 2026-12-17  
**Production Lock:** `LIVE_FUNDRAISING_ENABLED = False` (Mandatory Regulatory Gate active)

---

## Executive Summary

Phase 1 translated the approved lead mechanism (**Refined Mechanism A': Need-Weighted Capped 1:1 Matching and Automatic-Reversion Engine**) and the **Mandatory Amendment — Regulatory Compliance and Financial Responsibility** into a complete, locally runnable FastAPI + SQLite WAL + accessible mobile-first Progressive Web App prototype inside `~/aifurgood`.

Zero production money, live payment credentials, remote Git repositories, external LLM APIs, or restricted competition assets are present in the application. Every empirical number below explicitly separates `observed` local measurements, `derived` non-causal model inferences, `synthetic` simulator/stress-test runs, and `estimated` economics projections.

---

## 1. Implemented Architecture & End-to-End Workflows

Per [architecture-decision-record.md](file:///Users/hmarquardt/aifurgood/doc/architecture-decision-record.md) and [product-definition.md](file:///Users/hmarquardt/aifurgood/doc/product-definition.md), `src/pawdividend/` cleanly decouples six domain interfaces:

1. **`SimulatedPaymentAdapter` (`src/pawdividend/payment_adapter.py`):** Sandbox-only gateway abstraction enforcing `assert_sandbox_only("sandbox")` and rejecting `sk_live_`/`pk_live_` keys. Supports `authorize`, `settle`, `failed`, `canceled`, `refund`, and `reversal`.
2. **`CharityAdminService` (`src/pawdividend/charity_admin.py`):** Manages `registered_charity` and `independent_rescuer` records defaulting to `verification_status = "unverified"` and `official_tax_receipts_enabled = 0`, blocks independent rescuers from claiming qualified tax-exempt status (`501(c)(3)` / `LHDN s44(6)`), mandates administering partner charities, and enforces human review before needs become match- or reversion-eligible.
3. **`AccountingLedger` (`src/pawdividend/ledger.py`):** Thread-safe SQLite WAL `BEGIN IMMEDIATE` integer-cent reconciliation ledger separating `charitable_restricted`, `sponsor_match_pool`, and `platform_operating`. Implements non-cash commitments vs. settled budgets, idempotent designated contributions (never redirecting gifts to another animal), capped `1:1` matching, failed/canceled release, refund/reversal unwinding, and atomic expiration settlement respecting explicit `auto_reversion_consent` while leaving unclaimable pools as `unallocated_retained_cents` rather than funding ineligible rescues.
4. **`IntelligenceService` (`src/pawdividend/intelligence.py` & `src/pawdividend/open_models.py`):** Computes 5 separated non-causal assessments (`adoption_difficulty` + 95% CI, `predicted_visual_engagement`, `attention_disparity_index`, `documented_welfare_need`, `uncertainty_and_missingness`) with deterministic rules fallbacks and `responsible_care_penalty_applied = 0.0`.
5. **`ReceiptService` (`src/pawdividend/receipts.py`):** Generates unique watermarked acknowledgment (`RCPT-SIM-...`), sponsor settlement (`SPRC-SIM-...`), and correction (`CORR-SIM-...`) records for configurable US (`IRS Pub 1771`) and Malaysia (`LHDN s44(6)`) templates, strictly excluding sponsor matching from donor `donor_gift_cents`, plus annual statements and CSV/JSON reconciliation exports.
6. **`PrivacyService` (`src/pawdividend/privacy.py`):** Enforces RBAC across `donor`, `rescuer`, `sponsor`, and `charity_operator`, blocks US SSN / MY NRIC / card-pattern PII ingestion, encrypts contact references with `Fernet`, supports user JSON exports, and performs retention-aware erasure (`DEFAULT_RETENTION_DAYS = 2555`) preserving immutable accounting balances.

---

## 2. Research Findings Retained, Open-Data Fallback & Licensing Alignment

- **Retained from Phase 0B (`observed`):** Adoption difficulty and attention inequality are modeled strictly on the **animal/need supply side**; **zero donor-level ML match-ratio optimization** is present anywhere (`EXP-008` found no reliable targeting advantage over fixed `1:1` and was underpowered for heterogeneous effects). Automatic reversion consent is explicitly captured pre-campaign (`EXP-009` counterfactual rule).
- **Competition Data Isolation (`observed`):** Rather than bundling LightGBM/Ridge models trained on non-commercial PetFinder competition records inside web endpoints ([model-license-register.md](file:///Users/hmarquardt/aifurgood/research/model-license-register.md)), PawDividend ships **`pawdividend_austin_open_lr_v1`** (`3,669` bytes JSON), trained strictly on Public Domain City of Austin Animal Center episodes (`train_n=138,409`, `test_n=25,444` unseen `2023–2025`, `test_2023_2025_auroc=0.5936`, `brier=0.2253` on 8 non-medical intake attributes with `neutered_at_intake` deliberately omitted), paired with open Pillow visual heuristics, optional untuned ImageNet-1K `MobileNetV3-Large` ONNX (`11.33 MB`), and 16 procedurally synthesized portraits ([demo-asset-license-register.md](file:///Users/hmarquardt/aifurgood/research/demo-asset-license-register.md)).

---

## 3. Model Speed, Memory, Concurrency & Allocation Robustness

### Observed Local Phase 1 Benchmarks (`phase1_benchmarks_and_economics.json`)
- **Intelligence Inference Latency (`observed`, M2 CPU):** Cold load `45.37 ms`; warm `p50 = 9.50 ms`, `p95 = 9.79 ms` per portrait + profile (zero `torch` runtime import, avoiding macOS `libomp` crashes).
- **Concurrent Ledger Throughput (`observed`, 8 threads x 200 contributions):** Completed in `0.043 s` (`4,617.9 tx/s`, warm `p50 = 0.22 ms`, `p95 = 9.32 ms`), `reconcile_zero_overspend = True`, peak process RSS **`103.84 MB`**.

### Multi-Regime Allocation Stress Tests (`phase1_allocation_stress_tests.json`, `synthetic`)
Across `240` listings and `28` rescuers (completely independent of untouched Phase 0B holdouts) at a `40%` sponsor budget:

| Stress Regime (40% Budget Cap) | Popularity Risk Cov | Hybrid Risk Cov | Popularity Welfare Cov | Hybrid Welfare Cov | Hybrid Overall Cov | Hybrid Gini | Overspend |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Regime 1: Baseline Correlated** | `28.19%` | **`83.74%`** | `18.83%` | **`81.11%`** | `40.0%` | `0.2125` | `0` |
| **Regime 2: Heavy-Tailed Vet Costs** | `26.15%` | **`70.28%`** | `45.50%` | **`71.66%`** | `40.0%` | `0.3642` | `0` |
| **Regime 3: Uncorrelated Need vs Risk** | `25.33%` | **`67.42%`** | `43.10%` | **`66.40%`** | `40.0%` | `0.2717` | `0` |
| **Regime 4a: Unfavorable `-20%` Donor Drop** | `28.19%` | **`80.70%`** | `18.83%` | **`73.62%`** | `32.0%` | `0.2167` | `0` |
| **Regime 4b: Harsh `-40%` Donor Drop** | `28.19%` | **`70.03%`** | `18.83%` | **`62.03%`** | `24.0%` | `0.2447` | `0` |
| **Regime 5: Adversarial 2.2x Invoice Inflation** | `25.26%` | **`73.15%`** | `25.95%` | **`82.88%`** | `40.0%` | `0.1742` | `0` |

Even when steering away from popular pets is assumed to penalize organic match take-up by `-40%` (`Regime 4b`), `hybrid_pareto` still delivers **`2.48x`** the high-adoption-risk coverage (`70.03%` vs. `28.19%`) and **`3.29x`** the urgent welfare coverage (`62.03%` vs. `18.83%`) without sacrificing verified need alignment (`0` overspend cents throughout).

---

## 4. Transparent Operating Economics (`estimated`, `phase1_benchmarks_and_economics.json`)

To avoid misleading competition claims comparing raw server bills to real nonprofit operations, `economics.py` cleanly isolates **Technical Hosting**, **Payment Gateway Fees**, and **Organizational Ops (Verification, Sponsor Acquisition, Support/Moderation, Maintenance)** while keeping **`donor_gifts_skimmed_usd = $0.00`**:

| Scenario & MAU Tier | Hypothetical Gross Donor ($) | Technical Hosting Only (`$/mo`) | Payment Gateway Fees (`$/mo`) | Organizational Ops (`$/mo`) | Total Org Cost (`$/mo`) | Separate 5% Sponsor Admin Allowance (`$/mo`) | Net Operating Subsidy Needed (`$/mo`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Conservative `1,000` MAU** (`1.5%` conv) | `$270.00` | `$1.26` | `$13.89` | `$233.44` | `$248.59` | `$8.10` | `$240.49` |
| **Expected `1,000` MAU** (`2.5%` conv) | `$600.00` | `$1.26` | `$24.90` | `$104.13` | `$130.29` | `$18.00` | `$112.29` |
| **Expected `10,000` MAU** | `$6,000.00` | `$5.03` | `$249.00` | `$522.92` | `$776.95` | `$180.00` | `$596.95` |
| **Expected `100,000` MAU** | `$60,000.00` | `$28.04` | `$2,490.00` | `$2,809.15` | `$5,327.19` | `$1,800.00` | `$3,527.19` |
| **Favorable `1,000` MAU** (`4.5%` conv) | `$1,260.00` | `$1.25` | `$38.97` | `$47.98` | `$88.20` | `$37.80` | `$50.40` |
| **Favorable `10,000` MAU** | `$12,600.00` | `$5.02` | `$389.70` | `$235.19` | `$629.91` | `$378.00` | `$251.91` |

**Economic Insight:** Software infrastructure costs are minimal (`$1.26–$28.04/mo` across `1k–100k` MAU), confirming strong Low-Cost Deployment alignment. However, at early scale (`1,000–10,000` MAU), **human rescuer verification and support exceed technical hosting by 40x–180x** (`$104` vs. `$1.26` in Expected 1k), proving that an **explicitly disclosed external operating grant or charity-admin partnership** (rather than hidden donation fees or unrealistic SaaS margin assumptions) is required until volume scales.

---

## 5. Browser E2E Usability, Screenshots & Compliance Tests

- **Playwright Headless Chromium (`phase1_ui_e2e_summary.json`):** Tested mobile (`390x844`) and desktop (`1280x800`) viewports across all 5 ARIA tabs, keyboard arrow navigation, donor contribution -> simulated receipt, sponsor preview, rescuer fallback intake, operator reconciliation, and live SVG research sliders. Measured **`overflow = false`**, minimum interactive tap target **`44 px`**, **`0` console errors**, **`0` uncaught page errors**.
- **Captured Fictional Screenshots (`artifacts/public/screenshots/`):**
  - `mobile_donor_browse.png`, `mobile_donor_receipt.png`, `mobile_sponsor_builder.png`, `mobile_rescuer_intake.png`, `desktop_operator_reconciliation.png`, `desktop_impact_dashboard.png`.
- **Compliance & Regulatory Deliverables (`doc/`):**
  - [regulatory-compliance.md](file:///Users/hmarquardt/aifurgood/doc/regulatory-compliance.md)
  - [financial-responsibility-matrix.md](file:///Users/hmarquardt/aifurgood/doc/financial-responsibility-matrix.md)
  - [receipt-and-reporting-specification.md](file:///Users/hmarquardt/aifurgood/doc/receipt-and-reporting-specification.md)
  - [privacy-and-data-retention.md](file:///Users/hmarquardt/aifurgood/doc/privacy-and-data-retention.md)
  - [live-operation-approval-checklist.md](file:///Users/hmarquardt/aifurgood/doc/live-operation-approval-checklist.md)

---

## 6. Recommended Phase 2 Validation and Deployment Plan

Before authorizing any public demo host, non-sandbox payment key, or charity pilot:
1. **Legal, Tax & Operating Partner Onboarding:** Execute qualified US/Malaysian legal review (`House to House and Street Collections Act 1947`, `ROS/CLBG`, `LHDN §44(6)`, `FSA 2013` / `PDPA 2024`, US state solicitation / `IRS §501(c)(3)` / CCV rules) per [live-operation-approval-checklist.md](file:///Users/hmarquardt/aifurgood/doc/live-operation-approval-checklist.md). Confirm authorized operating charity entity.
2. **Pre-Submission Competition Polish (`<= 2027-02-21` / `2027-02-28`):** Reconfirm live Kaggle rules, record the 3-minute demonstration video following [demo-storyboard.md](file:///Users/hmarquardt/aifurgood/reports/demo-storyboard.md), export public MIT repo excluding `data/`, `artifacts/private/`, and `.db` files, and submit [phase_1_kaggle_reproducible.ipynb](file:///Users/hmarquardt/aifurgood/notebooks/phase_1_kaggle_reproducible.ipynb).
3. **Phase 2 Empirical Conversion Pilot (Post-Approval Only):** Once authorized on an approved partner charity sandbox/portal, run a pre-registered A/B pilot measuring *actual* donor conversion (`popularity` vs `overlooked + welfare` surfacing), *actual* corporate sponsor take-up of `auto_reversion_consent`, and *actual* rescuer verification time per intake to validate the currently unvalidated economics assumptions.
