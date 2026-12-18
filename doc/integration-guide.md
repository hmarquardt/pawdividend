# Integrating PawDividend into another organization's platform

PawDividend is MIT-licensed fundraising infrastructure. An established charity, shelter network or rescue platform can reuse the **engine** without adopting the reference application, or run the reference application as-is. Nothing here authorises live fundraising: `LIVE_FUNDRAISING_ENABLED = False` and the [live operation checklist](live-operation-approval-checklist.md) still apply.

## 1. What is reusable

| Layer | Module | Use it when |
|---|---|---|
| Restricted-fund ledger | `pawdividend.ledger.AccountingLedger` | You need designated-need gifts, capped 1:1 sponsor matching, consented reversion, refunds/reversals and reconciliation with integer minor units |
| Beneficiary routing | `pawdividend.eligibility` | You must resolve, per transaction, which verified charity may receive funds |
| Allocation policy | `pawdividend.allocation_research.allocate_reversion_grants` | You want the same documented-welfare + organization-rotation algorithm for choosing which needs receive unused sponsor funds |
| Match quote | `AccountingLedger.quote_match` / `POST /api/integration/v1/match-quote` | You need to preview a match in your own checkout without writing to the ledger |
| Welfare rules | `pawdividend.intelligence.IntelligenceService.evaluate_documented_welfare_need` | You want a transparent, reviewable need-priority score with no fitted parameters |
| Advisory comparator | `pawdividend.advisory.AdoptionOutcomeComparator` | You want the Austin research comparator as a labelled, non-authoritative signal |
| Care runway planner | `pawdividend.care_runway.CareRunwayPlanner` | You want a labelled planning estimate (US multi-shelter prior) for care duration and a suggested fundraising target; the operator supplies daily cost and may override |
| Payment boundary | `pawdividend.payment_adapter.PaymentAdapter` | You replace the simulated adapter with your processor in your own approved deployment |

## 2. Documented HTTP surface (reference application)

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/integration/v1/manifest` | GET | Capability list, invariants, licence, endpoint index |
| `/api/integration/v1/match-quote` | POST | Pure match preview for `{campaign_id, need_id, donor_amount_cents}`; returns `match_cents`, scope, window and reasons; writes nothing |
| `/api/advisory/adoption-comparator` | POST | Advisory Austin 30-day comparator with abstention and fallback |
| `/api/research/care-runway` | POST | Care-runway and fundraising-target planning estimate (operator-supplied daily cost; suggestion only; never sets eligibility, ranking or funding) |
| `/api/research/sustainability` | GET | Illustrative cost-recovery model (hypothetical inputs) |
| `/api/operator/reconcile` | GET | Full reconciliation report (operator role) |

All workspace endpoints require the server-issued capability cookie (`POST /api/session` first) and the `X-Sandbox-Intent: demo` header for writes. The manifest is deliberately explicit that these are simulation endpoints.

## 3. Embedding the engine in your own service

```python
from pawdividend.db import connect_db, init_schema
from pawdividend.receipts import ReceiptService
from pawdividend.payment_adapter import SimulatedPaymentAdapter
from pawdividend.ledger import AccountingLedger

conn = connect_db(db_path)
init_schema(conn)            # strict tables + zero-tax-receipt CHECK constraints
receipts = ReceiptService(conn, lock)
ledger = AccountingLedger(conn, lock, SimulatedPaymentAdapter(mode="sandbox"), receipts)
quote = ledger.quote_match(campaign_id="cmp_x", need_id="need_x", donor_amount_cents=2500)
```

Rules that travel with the code and must not be relaxed by an integrator:

1. **Currency** — one ISO code per organization, need, campaign and posting; reject before writing.
2. **Window** — `starts_at <= UTC now < expires_at`, enforced inside the settlement transaction.
3. **Beneficiary** — resolve the administering charity at the moment of each obligation and snapshot it on the contribution and postings.
4. **Disposition** — every minor unit of a terminal campaign has a recorded disposition (matched, reverted, retained, returned, held).
5. **Receipts** — personal gift and sponsor match are separate fields; official/tax flags are constrained to zero until a live deployment is approved.

## 4. Replacing the payment adapter (your deployment, your approvals)

Implement `PaymentAdapter.authorize/settle/refund_or_reverse`, return `PaymentEvent`s, and route real funds through your own processor into the charity's merchant account. Keep the adapter outside the ledger: the ledger never holds value. Verify that your implementation is idempotent per contribution reference and that your settlement evidence matches what `receipts.py` records.

## 5. What PawDividend does **not** provide

- Official tax receipts, statutory fundraising registration, AML/sanctions screening or legal advice.
- Custody, escrow, wallets or money transmission.
- Validated Malaysian adoption modelling (the Austin comparator is a labelled research signal only).
- A production-scale hosting architecture; see [ADR-0002](adr-0002-hosting-and-runtime-architecture.md) for the small-deployment decision and scaling notes.

## 6. Suggested integration path for an existing platform

1. Prototype with the reference application on loopback, using your own fictional needs.
2. Swap the seed data (`pawdividend/demo_data.py`) for fixtures derived from your own systems.
3. Keep the ledger and reconciliation; replace the persona switcher with your authentication.
4. Wire your payment adapter behind the existing lock and test with simulated events first.
5. Only then complete the [live operation checklist](live-operation-approval-checklist.md) with your counsel and accountant.
