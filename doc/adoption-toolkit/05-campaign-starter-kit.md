# 05 — Campaign starter kit

## 1. Campaign structure that fits the engine

| Element | Guidance |
|---|---|
| One theme, one currency | e.g. "Senior pets medical fund — myr" |
| Scope | `jurisdiction_scope` + eligible states + eligible categories; keep it narrow, it determines who receives matches |
| Match ratio | 1:1 capped (the engine only supports 1:1) |
| Per-gift cap | Small enough that many donors can participate: typically 10–20% of the pool |
| Window | 2–4 weeks; the UTC deadline is enforced, do not promise a soft extension |
| Unused funds | Ask the sponsor explicitly: retain or consented reversion |
| Admin allowance | Optional, paid by the sponsor, separate from the pool and the gift |

## 2. Need categories and what operators should verify

| Category | Typical evidence |
|---|---|
| `emergency_surgery` | Vet quote or admission note with procedure and estimate |
| `medical_treatment` | Consultation record, treatment plan or prescription |
| `rehabilitation` | Physiotherapy or follow-up plan with estimate |
| `vaccination_preventive` | Vaccination or preventive-care schedule |
| `nutrition_shelter` | Food, bedding or kennel supply request with price |
| `shared_facility` | Shelter equipment or facility repair quote (no individual animal) |

Approve a need only when the need is real, the amount matches the documented evidence and the beneficiary route is verified. Record the note; it is visible to the operator and the audit log.

## 3. Sample campaign copy (edit before use)

> **[CAMPAIGN TITLE]** — [SPONSOR] will match every gift to an approved need, up to [CAP] per gift, while the pool lasts.
>
> Every need below has been reviewed by [CHARITY] and has a documented veterinary estimate. You choose the specific animal you want to help; your gift only goes to that need.
>
> Matching is capped 1:1. When the pool is used up, or the campaign closes on [DATE] (UTC), gifts are still accepted but are not matched. Your acknowledgment shows your personal gift separately from any sponsor match.
>
> [CHARITY] is a registered [TYPE], registration [NUMBER]. This page is a fundraising demonstration powered by PawDividend; [insert your authorized receipting statement only if it applies].

## 4. Disclosure wording you can paste

- **Donor acknowledgment footer:** "Simulated prototype acknowledgment — not a registered donation and invalid for tax filing. Sponsor match is recorded separately and is not part of your personal gift."
- **Match preview:** "Estimated sponsor match RM X. Availability is checked when you submit."
- **Unused funds:** "Unused sponsor funds are either retained by the sponsor or, with recorded consent and operator authorisation, granted to other eligible needs in this campaign's scope."
- **Software:** "PawDividend is open-source software (MIT). [CHARITY] operates this campaign; Elastic Banana provides the software only."

## 5. Closing routine (about 15 minutes)

1. As operator, close matching with a short reason.
2. Read the reconciliation result; resolve any issue before telling the sponsor it is done.
3. Export the ledger CSV and send it to your finance contact.
4. Send the sponsor statement plus a one-paragraph summary.
5. Record completion notes on funded needs once the care is delivered.
6. Note for next time: what the sponsor asked, what donors asked, and what took the most time.
