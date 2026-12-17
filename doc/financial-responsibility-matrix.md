# Financial Responsibility & Control Matrix

**Core Principle:** PawDividend is **open-source reconciliation and fundraising recommendation software**. It is **not** a charity, fiscal sponsor, custodian, escrow agent, payment processor, money transmitter, or tax adviser.

---

## 1. Party-by-Party Responsibility Boundary

| Party | Permitted Role in Production Model | Prohibited / Non-Role of PawDividend Software | Mandatory Pre-Live Controls |
|---|---|---|---|
| **PawDividend Codebase / Contributors** | Open-source software (`MIT` code), deterministic allocation ranking, integer-cent reconciliation schema, simulated sandbox testing. | Never takes custody of funds; never routes live API keys; never issues legally valid tax receipts unconfigured; never acts as legal custodian or advisor. | `LIVE_FUNDRAISING_ENABLED = False` hardcoded default; no payment gateway secrets in repo. |
| **Deploying Authorized Charity Operator** | Legally registered charity (`501(c)(3)` US or ROS/CLBG/Trustee/§44(6) MY) operating the portal; approves organizations, verifies animal needs, controls bank account(s), authorizes grant disbursements, signs receipts. | Cannot rely on unverified ML scores as automated disbursement approval; cannot issue official tax receipts to independent unverified rescuers. | Sign off [live-operation-approval-checklist.md](file:///Users/hmarquardt/aifurgood/doc/live-operation-approval-checklist.md); configure jurisdiction templates & merchant accounts. |
| **Licensed Third-Party Payment Processor** (`Phase 2+` External Adapter) | Executes card/ACH/FPX/DuitNow authorization, settlement, PCI-DSS compliance, chargebacks, and direct settlement into charity's bank account. | Not built into PawDividend; Phase 1 uses `SimulatedPaymentAdapter` exclusively. | Written merchant agreement directly with the authorized operating charity; webhook signature verification. |
| **Approved Partner Shelter / Registered Charity** | Submits verified institutional or animal-specific needs; confirms fulfillment evidence; receives charity-controlled payouts. | Cannot override sponsor geographic/category restrictions; cannot receive donor gifts silently redirected from other animals. | Verified legal registration & authorized signatory verified in `CharityAdminService`. |
| **Independent Rescuer** | Submits fictional/real care documentation and animal funding needs **strictly under the fiscal & operational oversight of an approved administering charity**. | **Never** represented as a tax-deductible qualified charity; does not handle raw donor funds outside partner charity disbursement rules. | `administering_charity_id` must link to a `verified` organization record before any need becomes eligible. |
| **Business Sponsor** | Commits matching pool rules & caps; **explicitly consents** (or declines) automatic unused-pool reversion; optionally funds separate disclosed admin subsidy. | Cannot dictate donor-level ML match discrimination; cannot claim donor contributions on its own tax receipts; cannot assume sponsor pool reverts without explicit contract consent. | Signed sponsorship agreement, verified payment settlement (never confusing unfunded commitment with cash received), explicit consent flag logged in `audit_log`. |
| **Community Donor** | Selects specific eligible animals/needs; receives transparent acknowledgment showing personal gift amount separate from sponsor match. | Cannot force unapproved entities into eligibility; cannot treat `SIMULATED` receipts or sponsor-matched dollars as personal tax deductions. | Clear checkout disclosure, accurate single-donor receipt total, access to refund/reversal & annual summary views. |

---

## 2. Fund & Ledger Separation Invariants

| Ledger Bucket | Source of Funds | Legal & Accounting Status | Cross-Use Allowed? |
|---|---|---|---|
| `charitable_restricted` | Donor contributions & settled reversion grants | Restricted charitable funds under charity's legal control & donor designation | **NO** — never debited for platform SaaS/operating fees unless explicitly authorized & separately disclosed. |
| `sponsor_match_pool` | Sponsor campaign commitments / settlements | Earmarked sponsor match reserve; tracks `committed -> settled -> reserved -> allocated -> reverted_grant` or `unallocated_sponsor_retained` | **NO** silent conversion without `auto_reversion_consent=True` AND operator authorization. |
| `platform_operating` | Explicitly separate sponsor administrative allowance OR external operating grant/subsidy | Commercial/operating revenue covering hosting, processor fees, moderation, verification | **Strict separation** from restricted donations and match pools verified by automated reconciliation checks. |

---

## 3. Lifecycle State Separation (`Never Equate Commitments with Settled Cash`)

1. **`commitment`**: Sponsor pledges `$X` match pool (non-cash accounting memo until funded).
2. **`authorized_payment`**: Donor payment authorized by simulation/gateway, awaiting settlement.
3. **`settled_payment`**: Cash/simulated settlement confirmed. Only settled amounts count toward received charitable cash or funded match capacity.
4. **`allocation`**: Restricted funds assigned to specific approved animal/shelter need ID matching campaign scope & donor designation.
5. **`disbursement`**: Operator-authorized payout release record from charity account to veterinary/shelter beneficiary (simulated memo in Phase 1).
6. **`refund` / `reversal`**: Contested/returned settlement producing a balancing negative correction receipt (`CORR-SIM-...`) and restoring or releasing unspent match capacity cleanly.
7. **`failed` / `canceled`**: Unsuccessful checkout cleanly releasing temporary match reservations without inflating receipts.
