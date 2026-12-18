# PawDividend Adoption Toolkit

**Status: finalized for Phase 5A owner review (2026-12-18).** Reference simulation demo live and health-checked: https://pawdividend.elasticbanana.com/ (simulation only — no real payments).

Practical, openly licensed (CC BY 4.0) resources for an animal welfare organization that wants to implement PawDividend for its own fundraising. Start with the [one-page marketing guide](06-one-page-marketing-guide.md) if you are a shelter or charity operator evaluating the product. These are **advisory resources**, not legal, tax, accounting or regulatory advice; the strategies are suggestions and **not validated** by experiment. Elastic Banana does not run fundraising campaigns, recruit sponsors or act as a fiscal sponsor, and nothing here is legal, tax, accounting or regulatory advice.

> **Evidence honesty.** Every strategy below is a *suggestion* from general fundraising practice and from PawDividend's own design. None has been validated by a controlled trial on PawDividend users: no donor, sponsor or partner has been measured (see `research/phase-2b-claims-and-economics.md`). Where a number appears it is illustrative, not a forecast.

## At a glance

| Question | Short answer |
|---|---|
| **What you get** | An open-source fundraising workspace (MIT code, CC BY 4.0 docs): documented-care need approval, designated-need gifts, capped 1:1 sponsor matching, consented reversion grants, a double-entry ledger and reconciliation, and watermarked simulated receipts |
| **What you must supply** | A named charity operator (approves needs, closes campaigns, reconciles), your charity's legal/registration/tax position, hosting (small container ≈ US$3–5/month or the Cloudflare Workers path), sponsor relationships, and your own payment channel and legal receipts before any live campaign |
| **What it costs** | No software licence fee. Technical hosting is tiny (≈ US$1.26/month at 1,000 monthly visitors in the illustrative model); human verification and support dominate (≈ US$137/month standalone expected at 1,000 visitors, ≈ US$85 integrated — an explicit gap after a 5% sponsor allowance). Replace every figure with your own quotes |
| **What it does not do** | No live payments or official tax receipts in this build; no guaranteed match; no Malaysian adoption prediction; no model decides funding |
| **Where to start** | [One-page marketing guide](06-one-page-marketing-guide.md) → [Deployment quickstart](00-deployment-quickstart.md) → [Launch readiness checklist](04-launch-readiness-checklist.md) → [Operator implementation guide](08-operator-implementation-guide.md) |

## Contents

| # | Resource | Use it for |
|---|---|---|
| 00 | [Deployment quickstart](00-deployment-quickstart.md) | Stand up a simulation pilot yourself: local run, settings, container, pre-launch checks |
| 01 | [Marketing playbook](01-marketing-playbook.md) | Sponsor acquisition, donor engagement, community partnerships, campaign promotion, sponsor retention, ongoing sustainability |
| 02 | [Sponsor pitch sheet](02-sponsor-pitch-sheet.md) | One-page, fill-in the blanks conversation starter with a local business or foundation |
| 03 | [Illustrative operating economics guide](03-operating-economics-guide.md) | Replace the placeholder figures with your own hosting, volunteer and payment costs |
| 04 | [Launch readiness checklist](04-launch-readiness-checklist.md) | What must be true before a first real campaign |
| 05 | [Campaign starter kit](05-campaign-starter-kit.md) | Campaign structure, need categories, sample copy, consent and disclosure wording, reconciliation routine |
| 06 | [One-page marketing guide](06-one-page-marketing-guide.md) | The core message, audiences, a launch week and how to know it is working |
| 07 | [Sponsor outreach suggestions](07-sponsor-outreach-suggestions.md) | Who to approach first, a small specific ask, message templates and honest answers to objections |
| 08 | [Operator implementation guide](08-operator-implementation-guide.md) | Roles, a seven-step implementation path, daily routine, settings that matter and records to keep |

## Printable and downloadable formats

- **Combined print sheet:** [printable/adoption-toolkit-print.html](printable/adoption-toolkit-print.html) — open in a browser and print or save as PDF.
- **PDF:** [adoption-toolkit.pdf](adoption-toolkit.pdf) — generated locally with headless Chromium.
- **Editable sources:** the Markdown files above; each sheet is short enough to adapt in a text editor.

## Boundaries to keep

1. **Simulation first.** PawDividend ships with live fundraising locked. Read `doc/live-operation-approval-checklist.md` and have your own counsel and accountant confirm your jurisdiction before soliciting real money.
2. **Charitable funds are not software funding.** Restricted gifts, sponsor match pools and reversion grants are never operating revenue. If a sponsor pays an administration allowance, that is a separate commercial arrangement with its own tax and registration questions.
3. **No guaranteed outcomes.** "More attention for overlooked animals" is a design goal, not a measured result. Say "designed to" rather than "proven to".
4. **Never overstate a match.** The match is capped at 1:1, depends on pool availability and the UTC window, and can be zero. Use the in-app match preview wording.
5. **Never claim a tax receipt.** PawDividend acknowledgments are simulated and carry a watermark; they are not official tax receipts.
6. **Keep the audit trail.** Close campaigns with a reason, reconcile to `PASS`, and export the ledger for your finance lead.

## Licence and attribution

These resources are licensed under CC BY 4.0 ([LICENSE-DOCS](../../LICENSE-DOCS)). Attribution when adapting: "Adapted from the PawDividend Adoption Toolkit by Elastic Banana, licensed under CC BY 4.0."
