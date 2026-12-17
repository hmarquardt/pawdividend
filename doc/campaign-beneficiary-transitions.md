# Campaign and beneficiary state transitions

| Stored campaign state | New match | Operator action |
|---|---|---|
| `draft_committed` | Unavailable. A commitment is neither funded sponsor capacity nor a receipt. | Close the unfunded fixture with a reason before its end, or close after the deadline. A new campaign can be opened through sponsor intake. |
| `active` | Permitted on the half-open interval `starts_at <= UTC now < expires_at`, subject to currency, scope and approved beneficiary. | After the deadline, review settlement. Before the deadline, explicitly close early with an audit reason. |
| `expired_pending_authorization` | Unavailable. | Record grant authorization and retry in a new transaction. |
| `expired_suspended_pending` | Unavailable. The held balance and historical postings remain visible. | Revalidate original active obligations and scoped candidates. Retry after reinstatement and eligibility review. No automatic reassignment while held. |
| `expired_settled`, `closed` | Unavailable. | Closure replay has no financial effect. |
| `closed_with_post_close_adjustment` | Unavailable. | Corrections remain append-only. Closure replay has no financial effect. |

Server UTC is sampled inside the serialized gift transaction. At the exact expiry instant a match is unavailable. The prototype uses operator-triggered settlement review. A deadline passes without creating a grant. An otherwise eligible personal gift can still settle without a match if the donor opted for that possibility. The UI offers active campaigns during checkout.

A gift requires a current approved need with capacity, a verified beneficiary and, for independent rescues, a verified registered administering charity in the same jurisdiction and currency. The request deliberately snapshots the resolved route on the contribution, committed reservation and posting. A simulation settles or fails synchronously. Active reservation rows and async authorization/capture have no public API in this candidate. No pending provider workflow is claimed.

A suspension prevents new obligations immediately at the next serialized transaction. Settlement holds when a campaign has a currently ineligible route on a still-outstanding credit or a scoped approved reversion candidate has lost its route. Existing valid postings are preserved. Explicit reinstatement and review allow settlement to resume. A refund may proceed during suspension against the original transaction and route. A suspended campaign retains any balance restored by an unwind. Reversion requires separate sponsor consent and an explicit operator authorization flag. An omitted grant authorization leaves unused consented funds pending. The allocation policy applies documented welfare with an organization rotation penalty, capacity and regional boundaries. Shared needs take their organization's region.
