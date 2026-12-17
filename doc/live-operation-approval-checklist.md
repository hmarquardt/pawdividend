# Mandatory Production & Live-Operation Approval Checklist

**HARD GATE:** Live fundraising (`LIVE_FUNDRAISING_ENABLED`) **MUST REMAIN DISABLED (`False`) BY DEFAULT**. Completion of the Phase 1 prototype or Kaggle hackathon demonstration **does NOT authorize** accepting real donations, processing live cards/bank transfers, issuing valid tax receipts, or launching public fundraising.

Every item below must be formally signed off before switching any deployment from `sandbox` to `live`:

---

## Gate 1 — Governance & Explicit Owner Authorization
- [ ] Written, dated **Explicit Owner Approval** authorizing real-world operation.
- [ ] Confirmed legal identity of the **Authorized Operating Organization** (registered US `§501(c)(3)` or Malaysian ROS Society / SSM CLBG / Trustee NGO). PawDividend contributors do **not** act as operator/custodian.
- [ ] Public domain, TLS certificates, incident-response contact, and terms of service/privacy policy published cleanly separate from Kaggle research repositories.

## Gate 2 — Jurisdiction-Specific Legal & Tax Review
- [ ] Qualified US and/or Malaysian charity/nonprofit legal counsel review completed (verifying solicitation permits, CA AB 488 / Charleston Principles / state registrations or PDRM House to House Act compliance).
- [ ] Corporate sponsorship & Commercial Co-Venturer (CCV) agreements drafted and reviewed for each sponsor campaign (confirming IRC §513(i) / Malaysian tax treatment & automatic-reversion contract wording).
- [ ] Qualified CPA / Chartered Accountant sign-off on **receipt templates** (`IRC §170(f)(8)` in US; **LHDN §44(6)** serial receipt rules in Malaysia) before toggling `official_tax_receipts_enabled = True` per organization.
- [ ] Cross-border restriction rules & OFAC / Malaysian AMLA screening workflows verified if accepting cross-border funds.

## Gate 3 — Payment & Custodial Architecture Approval
- [ ] Replace `SimulatedPaymentAdapter` with a **PCI-DSS compliant, licensed payment processor adapter** (e.g., Stripe / PayPal Giving / BNM-licensed PayNet FPX/DuitNow acquirer) connected **directly to the authorized charity's merchant account**.
- [ ] Webhook cryptographic signature verification, chargeback/dispute handling, and idempotent settlement reconciliation tested in payment-provider sandbox before production keys.
- [ ] Independent confirmation that the platform software never holds custody of donor funds or unlicensed stored-value / e-money balances.

## Gate 4 — Beneficiary Verification & Fraud Controls
- [ ] Documented offline Know-Your-Charity (`KYC` / KYB) onboarding SOP confirming registration certificates, bank account ownership, and authorized signatories.
- [ ] Signed **Fiscal/Administrative Oversight Agreement** between each Partner Charity and any charity-administered Independent Rescuer (independent rescuers never represented as standalone tax-exempt charities).
- [ ] Operator dual-control review procedure for high-value medical expenses, vet invoices, and reversion-grant allocations.

## Gate 5 — Financial Reconciliation & Audit Controls
- [ ] Migration from local SQLite file to backed-up managed ACID relational database (e.g., PostgreSQL with point-in-time recovery and immutable audit logs).
- [ ] Confirmed segregation of `charitable_restricted`, `sponsor_match_pool`, and `platform_operating` bank accounts / sub-ledgers matching reconciliation exports.
- [ ] Periodic third-party accounting reconciliation test (`0` unaccounted minor units across settlements, refunds, reversals, and reversion grants).

## Gate 6 — Security, Privacy & Model Licensing Clearance
- [ ] Production secrets vault, strong MFA for `charity_operator` accounts, rate limiting, WAF, and automated dependency vulnerability scanning enabled.
- [ ] Privacy impact assessment & PDPA 2024 Amendments (DPO appointment + 72-hour breach protocol if applicable) / US state privacy notices deployed.
- [ ] **Competition Model & Asset Clearance:** Verified that zero Kaggle competition photographs, descriptions, or restricted competition-trained weights are shipped in public production endpoints (using Austin Public Domain / synthetic / independently licensed models unless explicit written Kaggle permission obtained).
