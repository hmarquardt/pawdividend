# 03 — Illustrative operating economics guide

**This is a template, not a forecast.** Replace every placeholder with a real quote from your own provider and your own volunteer or staff arrangements. PawDividend's own figures are hypothetical; nobody has been asked to pay anything.

## 1. Cost lines to fill in

| Line | Placeholder | Your figure |
|---|---:|---:|
| Hosting (small container or 1 GB VPS) | USD 5–12 / month | |
| Backups / object storage | USD 0–3 / month | |
| Domain (already owned or new) | USD 0–15 / year | |
| TLS | USD 0 (Let's Encrypt or proxy) | |
| Maintenance (patch OS, renew TLS, update lock) | [hours/month] × [rate] | |
| Campaign administration (approve needs, answer donors) | [hours/month] × [rate] | |
| Payment processing on gifts (if live) | [%] + [fixed] per gift | |
| Total | | |

**Reference points from PawDividend's own model (hypothetical):** standalone USD 137.03/month, inside an existing charity USD 84.97/month at 1,000 monthly visitors, dominated by volunteer-priced labour rather than compute. Machine-readable grid: `artifacts/public/phase2c_fundraising_sensitivity.json`. Runtime inference is negligible: the advisory comparator takes about 0.04 ms per animal on a laptop CPU.

## 2. Sources of cost recovery (each is an agreement your organization has to make)

| Option | Typical shape | Who pays | Must remember |
|---|---|---|---|
| Hosting supplied by the charity | In-kind | Charity | Costs nothing but needs an owner who patches it |
| Grant for civic/open-source tooling | Fixed sum | Funder | Reporting burden |
| Sponsor administration allowance | e.g. 5% of the sponsor's match commitment | Sponsor, separate from the charitable gift | Commercial payment; tax and registration questions |
| Platform sponsor subscription | Fixed monthly | A corporate supporter | Must buy no charitable benefit and create no donor influence |
| Participating-charity software fee | Fixed monthly | Charity's **unrestricted** funds | Never from restricted donations |

## 3. Three questions your board will ask

1. **"Who holds the money?"** Your existing payment channel and bank account; PawDividend is a ledger, not a custodian.
2. **"What happens if the sponsor pool is not fully used?"** Either retained by the sponsor or, with recorded consent and operator authorisation, granted to eligible needs — the settlement statement shows the split.
3. **"What does a donor actually get?"** A watermarked, simulated acknowledgement unless and until your organization is authorised to issue official receipts; the personal gift is always shown separately from the match.

## 4. Before you quote any number publicly

- Get one real hosting quote cheap enough to fit the table.
- Count your own admin hours for one campaign.
- Write the words "illustrative" or "estimated" next to every projection you publish.
- Do not publish a "break-even" claim unless you have a signed payer.
