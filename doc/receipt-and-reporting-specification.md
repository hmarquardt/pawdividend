# Receipt and Reporting Specification (Phase 1 & Production Contract)

**Objective:** Ensure every acknowledgment, financial export, and reconciliation report strictly separates donor gifts from sponsor match funds, enforces jurisdiction accuracy (US vs. Malaysia), disables official tax receipts in prototype mode, and preserves an auditable integer-cent paper trail.

---

## 1. Receipt Types & Mandatory Rules

1. **Simulated Prototype Guard:** Every receipt generated while `LIVE_FUNDRAISING_ENABLED = False` (or while an organization's `official_tax_receipts_enabled = False`) MUST carry the banner:  
   `SIMULATED PROTOTYPE ACKNOWLEDGMENT — NOT A REGISTERED DONATION AND INVALID FOR TAX FILING`
2. **Strict Match Separation:** A donor's contribution acknowledgment (`donor_gift_cents`) MUST report **only the donor's own settled cash contribution**. Matching funds committed or paid by a business sponsor (`matched_sponsor_cents`) MUST be displayed solely as informational context ("Campaign Sponsor Matched Separately: ...") and accounted on a **separate sponsor record**.
3. **Separate Revenue Classification:** Records explicitly distinguish:
   - `charitable_donation` (donor cash gift to restricted animal/shelter need)
   - `sponsor_match_allocation` (sponsor match triggered by qualifying gift)
   - `sponsor_reversion_grant` (unspent sponsor match pool converted into direct grant with consent + operator authorization)
   - `platform_operating_allowance` (explicitly separate sponsor admin support, non-charitable unless structured under specific charity fee agreement)
   - `non_deductible_contribution` (donations to verified charities lacking tax-exempt deductibility, or administered rescue support where deductible rules are unconfirmed)
4. **Unique Identifiers & Correction Chain:**
   - Settled contribution acknowledgments: `RCPT-SIM-YYYYMMDD-XXXXXX`
   - Sponsor settlement / reversion records: `SPRC-SIM-YYYYMMDD-XXXXXX`
   - Refund / reversal correction records: `CORR-SIM-YYYYMMDD-XXXXXX` referencing `supersedes_receipt_id` so audit histories remain append-only.
5. **Failed / Canceled / Unfunded Commitments:** Unfunded pledges, failed charges, and canceled transactions NEVER receive contribution receipts.

---

## 2. Jurisdiction-Specific Configurable Templates

### United States Template (`jurisdiction = "US"`)
- **Fields:** Unique receipt ID, transaction timestamp UTC, donor display identifier (no SSN/TIN in prototype), operating charity legal name & EIN/registration placeholder (`UNVERIFIED` until verified), exact cash amount contributed by donor (`USD`), goods-or-services statement (*"No goods or services were provided in exchange for this contribution"* per **IRC §170(f)(8)** / IRS Pub 1771), designated restriction/beneficiary name, tax deductibility status (`NON-DEDUCTIBLE / SIMULATED` in Phase 1).

### Malaysia Template (`jurisdiction = "MY"`)
- **Fields:** Unique receipt ID, transaction timestamp (UTC / MYT), contributor display identifier (no real NRIC/Passport/TIN collected in prototype), operating charity legal name & ROS/SSM/Trustee number, **LHDN Section 44(6) Approval Status** (`Approved` vs `Not Approved / Unverified`), exact amount in `MYR` (or displayed USD equivalent if sandbox multi-currency), beneficiary restriction (noting independent rescuer cases are administered under the verified NGO's control), clear disclaimer regarding Income Tax Act 1967 §44(6) deductibility.

---

## 3. Reporting, Reconciliation & Accounting Exports

| Report / Export | Format | Contents | Audience |
|---|---|---|---|
| **Transaction Acknowledgment** | JSON & HTML/Print View | Per-contribution single-donor gift record + separate informational match line + simulation watermark | Donor |
| **Sponsor Campaign Settlement & Match Statement** | JSON & HTML | Committed pool, settled funding, matched allocations by animal/need, reversion grant allocations (with consent timestamp), `unallocated_sponsor_retained` or `unallocated_ineligible_retained`, separate admin allowance | Business Sponsor & Operator |
| **Annual Contribution Statement** | JSON / Printable View | Calendar-year aggregation of settled donor gifts net of refunds/reversals, categorized by deductible vs. non-deductible & restricted designations | Donor & Sponsor |
| **Restricted-Fund & Ledger Reconciliation Export** | `CSV` & `JSON` | Double-check table verifying `initial_pool == matched + reverted_grants + active_reserved + remaining + unallocated`, zero cross-bucket leakage (`charitable_restricted` vs `platform_operating`), itemized per-beneficiary sub-totals | Charity Operator & External Auditor |

---

## 4. Configurable Retention Policy

- **Default Policy (`retention_days = 2555`, ~7 years):** Mirrors IRS and Malaysian LHDN statutory financial recordkeeping windows.
- **Erasure vs. Accounting Integrity:** User profile PII (display handle / encrypted contact metadata) can be anonymized upon deletion request **after verifying no active hold**, while immutable integer-cent ledger rows and pseudonymous receipt IDs remain preserved as required for financial audit integrity.
