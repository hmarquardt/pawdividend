# 04 — Launch readiness checklist for an implementing organization

Work top to bottom. Do not skip a section because it feels bureaucratic; each one exists because a real fundraising failure mode lives there.

## A. Authorization and legal

- [ ] Legal and accounting advisers confirmed the approach for our jurisdiction (solicitation rules, receipts, tax treatment of sponsor payments).
- [ ] Registered charity status is real and recorded; no fictional verification flags are used in production.
- [ ] Written agreement with the payment provider naming our organization as merchant of record.
- [ ] Sponsor agreement template reviewed: pool amount, cap, dates, unused-funds option, reporting, acknowledgement use.
- [ ] Board resolution or delegated authority to run a campaign and to approve needs.

## B. Software configuration (live is still out of scope here)

- [ ] Running the latest tagged release with `LIVE_FUNDRAISING_ENABLED = False` until approval is complete.
- [ ] `PAWDIVIDEND_SECURE_COOKIES=1`, TLS on, proxy trust configured only for our proxy.
- [ ] Our own seed data (needs, animals, organizations) loaded with fictional placeholders removed.
- [ ] Our authentication replaces the sandbox persona switcher before any private data exists.
- [ ] Release artifact rebuilt from our fork; `scripts/31_verify_release_candidate.py` passes.

## C. Operations and roles

- [ ] Named operator who approves needs within one working day.
- [ ] Named reviewer who verifies organizations (and someone to cover holidays).
- [ ] Backup person for settlement and reconciliation.
- [ ] Weekly routine: check reconciliation, export ledger to finance, note anything unresolved.
- [ ] Escalation route for a donor complaint or a sponsor question.

## D. Campaign set-up

- [ ] Campaign scope (regions, categories) written, and checked so no eligible need silently falls outside.
- [ ] Currency and jurisdiction confirmed; no cross-currency mixing.
- [ ] Start and end dates (UTC) agreed with the sponsor.
- [ ] Unused-funds option recorded with the sponsor's consent.
- [ ] Match preview wording checked with a person who has never seen the product.

## E. Testing before launch

- [ ] Simulated end-to-end campaign on loopback: approval → sponsor pool → donor gift → receipt → close → reconcile PASS.
- [ ] Donor receipt shows the personal gift separately from the sponsor match.
- [ ] Failure paths: failed payment, canceled payment, duplicate submit, out-of-scope need, expired campaign.
- [ ] Mobile and desktop checked on real devices (`doc/physical-device-acceptance-checklist.md`).
- [ ] A person who has never seen the product completes a simulated gift unaided.

## F. Day-one and closing

- [ ] Announcement copy checked: never implies a match is guaranteed or a receipt is tax-deductible.
- [ ] Closing reminder to sponsor; close with a recorded reason.
- [ ] Settlement statement and reconciliation report sent to sponsor within a week.
- [ ] Funds released to the described care; evidence recorded in the need's completion note.
- [ ] Short retrospective: what we would repeat, what we would change, are we willing to do a second campaign?
