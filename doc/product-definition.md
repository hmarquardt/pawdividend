# PawDividend Product Definition (Phase 1 Sandbox Prototype)

**Project:** PetFinder.my AI Fur Good (`PawDividend` — provisional workspace label)  
**Approved Lead Mechanism:** Refined Mechanism A' — Need-Weighted Capped `1:1` Matching and Automatic-Reversion Engine  
**Status:** Phase 1 Local Sandbox Prototype (Simulated transactions only; live fundraising disabled by default)

---

## 1. Product Focus & Explicit Scope Boundary

PawDividend is focused, open-source fundraising infrastructure intended for deployment by authorized charitable organizations or qualified fundraising operators. Consistent with Phase 0B evidence, PawDividend **does not** attempt:
- Donor-level ML match-ratio personalization (excluded after `EXP-008` found no reliable improvement over fixed `1:1` in an underpowered historical comparison),
- Social networking, general pet ownership management, or commercial marketplaces,
- Reliance on external LLMs or live scraping of PetFinder.my production services.

Instead, the product applies calibrated adoption-difficulty and attention-disparity intelligence exclusively to **surface overlooked animals and verified funding needs**, enforces **Pareto need-weighted sponsor pool allocation** (`EXP-010`), guarantees **integer-cent reconciliation and idempotency** (`EXP-011`), and turns unspent sponsor reserves into **automatic direct grants upon explicit sponsor consent** (`EXP-009`).

---

## 2. Participant Roles, Journeys, Incentives & Unvalidated Assumptions

All operational roles run inside a mobile-first Progressive Web Application (PWA), plus an operator administration view enforcing regulatory controls.

### Role 1: Community Members and Donors
- **End-to-End Journey:**
  1. Open mobile-first campaign feed displaying clearly labeled `[SIMULATED]` animals and itemized needs.
  2. Discover overlooked, high-need animals flagged with plain-language, non-causal intelligence context (predicted adoption difficulty, attention gap vs. visual score, documented expense severity, missingness/uncertainty badge).
  3. Select a specific approved animal or shared-shelter need (preserving donor designation).
  4. Review transparent split between donor gift, optional capped `1:1` sponsor match reservation, and separate platform operating subsidy notice.
  5. Complete sandbox payment authorization & settlement -> receive immediate simulated transaction acknowledgment (explicitly stating sponsor match is excluded from donor's personal gift record and `SIMULATED — INVALID FOR TAX FILING`).
  6. Track progress, refunds/reversals, and annual simulated giving statements.
- **Value Proposition & Return Incentive (`Product Hypothesis`):** Donors see quantified *why this animal gets overlooked* context rather than popularity bias, receive capped `1:1` leverage when sponsor pools exist, and inspect exact rupee/ringgit/dollar accounting showing their designated gift never silently redirects elsewhere.
- **Unvalidated Assumptions:**
  - Whether donors convert at higher or comparable rates when shown overlooked adult/mixed-breed animals instead of high-Pawpularity "cute puppy/kitten" listings (`EXP-010` donor elasticity gap).
  - Whether transparency around need-weighting and reversion drives repeat visits without gamified social feeds.

### Role 2: Animal Rescuers and Shelters
- **End-to-End Journey:**
  1. Register under an organization record distinguishing **registered qualified charities** (default `unverified` until operator verification) from **independent rescuers** (strictly prevented from masquerading as qualified tax-deductible charities; administered through a verified partner charity).
  2. Complete a short (<2-minute) mobile intake: fictional animal attributes + optional portrait -> inspect instant intelligence diagnostics (with simple rules fallback if photo or fields are absent).
  3. Submit itemized funding needs tagged explicitly as `animal_specific` or `shared_shelter` with category, integer minor-unit target amount, urgency tier, and synthetic supporting documentation reference.
  4. Wait for operator eligibility verification -> monitor live direct donations, match reservations, and post-expiration reversion grants -> record simulated completion evidence once funded.
- **Value Proposition & Return Incentive (`Product Hypothesis`):** Smaller independent rescuers and regional shelters (whose animals wait >100 days at 2x–3x rates in Phase 0A/0B data) gain fair algorithmic visibility against famous high-volume accounts without needing marketing staff or copywriters.
- **Unvalidated Assumptions:**
  - Whether solo rescuers find mobile itemized intake and charity-administered fiscal oversight lightweight enough for recurring submissions.
  - Whether supply-side gaming (deliberately uploading poor photos or inflating itemized vet quotes) can be contained solely through operator review.

### Role 3: Business Sponsors
- **End-to-End Journey:**
  1. Define a committed campaign budget in integer minor units (`MYR` sen or `USD` cents), eligible geographic states/jurisdictions, eligible expense categories, campaign duration, and per-contribution `1:1` match cap (no donor-level ML ratio optimization).
  2. Review an **unaffected direct-grant vs. matching preview** (`EXP-009` arithmetic: explicitly noting unspent match money only beats an unconditional grant if unused funds revert to rescues).
  3. Explicitly check opt-in consent for **Automatic Unused-Pool Reversion** (converting leftover match funds at campaign expiry into operator-approved Pareto direct grants).
  4. Optionally declare a separate, disclosed sponsor administrative allowance in `platform_operating` (strictly segregated from charitable pools).
  5. Track live match consumption, expiration settlement audit logs, and CSV/JSON reconciliation reports showing every animal supported.
- **Why a Sponsor Would Choose PawDividend Over a Direct Donation (`Product Hypothesis`, Unvalidated):**
  1. **Zero Deadweight Risk via Reversion:** Unlike passive direct grants (no community engagement) or traditional expired matching pools (awkward unspent balances), automatic reversion lets a sponsor co-brand a community `1:1` drive while guaranteeing 100% of committed rescue capital supports verified overlooked animals even if donor turnout is low.
  2. **Auditable Fairness & Impact Reporting:** Sponsors receive item-level proof that funds reached high-need animals across multiple rescuers rather than going to top-ranked viral listings.
- **Unvalidated Assumptions:**
  - Sponsor acquisition willingness, preferred ticket sizes (MYR 2,000–50,000), and whether corporate CSR teams accept automatic reversion terms legally and financially.

### Role 4: Authorized Charity Operators (Compliance Gatekeepers)
- **End-to-End Journey:** Verify organization registrations/jurisdiction tax status, approve or reject itemized rescue needs, authorize post-expiration reversion grant disbursements, inspect restricted-fund reconciliation tables, process simulated refunds/reversals, and trigger deterministic demo resets (`POST /api/admin/reset-demo`).
