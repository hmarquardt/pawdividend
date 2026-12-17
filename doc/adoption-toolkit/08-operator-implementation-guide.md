# Operator implementation guide (simulation first)

*Advisory resource (CC BY 4.0). Not legal, tax, accounting or regulatory advice. PawDividend ships with live fundraising locked; follow `doc/live-operation-approval-checklist.md` with your own advisers before soliciting real money.*

## Who does what

| Role | Day-to-day job |
|---|---|
| **Charity operator** | Verifies organisations, approves needs against documented-care rules, closes campaigns with a reason, reconciles to PASS, exports the ledger. One or two named people per pilot. |
| **Shelter / rescuer** | Adds a fictional/test animal profile and an itemised need with a quote reference. Needs stay hidden until the operator approves them. |
| **Sponsor** | Sets a pool: budget, 1:1 cap, dates, eligible states/categories, consent for unspent funds. |
| **Donor** | Gives to one named need; sees the match preview and a simulated acknowledgment. |

## Implementation in seven steps

1. **Stand up the software in simulation.** Use the local quickstart (`00-deployment-quickstart.md`) or the reference demo https://pawdividend.elasticbanana.com/. Decide whether you self-host the standalone FastAPI + SQLite build (works anywhere) or use the Cloudflare Worker path (`doc/cloudflare-release-runbook.md`).
2. **Name the operator and the reviewer.** The operator role is a governance role, not a technical one: it is the human gate between a need and a donor.
3. **Collect the first needs honestly.** Every need carries an itemised cost, a quote/supporting-document reference and a realistic urgency tier. Do not include government IDs or contact details of individuals — the app rejects obvious PII patterns by design.
4. **Agree verification rules for organisations.** Registered charities may be verified; independent rescuers must be administered by a verified partner charity. Write down who checks what.
5. **Run one simulated campaign end to end** before talking publicly: sponsor pool → donor gifts → matches → close early with a reason → reconciliation PASS → CSV export. Keep the export.
6. **Publish the boundaries.** Tell visitors the demo is a simulation (no real payment, no tax receipt); if you move beyond simulation, put your own legal entity, receipts and payment provider behind it and have your counsel and accountant approve.
7. **Review and repeat.** After each campaign, look at which needs were funded, which were not, and whether sponsor consent settings matched your intent. Adjust the next pool accordingly, not the rules.

## Daily operating routine (about 15 minutes)

- Approve or reject new needs with a short note; check the organisation is verified.
- Watch pool usage; if a pool is nearly exhausted, tell donors the match preview will show zero when it runs out.
- Close expired campaigns with a reason; check **Reconciliation PASS**.
- Export the ledger CSV at the end of each week and keep it with your records.

## Configuration that matters

| Setting | What to choose |
|---|---|
| Sponsor consent for unused funds | Default **off** until the sponsor understands reversion grants; on means unused money *may* become grants to other approved needs, at operator discretion. |
| Match cap per gift | Start small (RM 50–100) to make each match visible and easy to audit. |
| Eligible states / categories | Keep narrow in a pilot; broader scope needs more approved needs to avoid an unused pool. |
| Session lifetime | Default 30 minutes; raise only for demo days, never for public production use. |
| Analytics | Off by default; enable only after registering your own approved analytics site. |

## Records to keep

- Exported ledger CSV/JSON for each closed campaign and the reconciliation result.
- Evidence notes attached to organisation verification and need approval.
- Sponsor written consent for match terms and any reversion consent.
- Donor acknowledgments clearly marked as simulated until a real provider replaces them.

## Escalate to your advisers before

- Accepting any real payment, gift or sponsorship money.
- Issuing any receipt or tax statement.
- Changing whether unspent funds may be reverted or retained.
- Handling personal data beyond the fictional demo profiles.
