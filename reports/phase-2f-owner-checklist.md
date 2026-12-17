# Phase 2F — owner checklist (answer each line; nothing below has been done on your behalf)

## A. Seven provenance confirmations (block any push)

Proposed holder **Hank Marquardt**, publishing identity **Elastic Banana**. Full wording: `doc/provenance-confirmation-checklist.md`.

| # | Confirm | ☐ |
|---|---|---|
| 1 | Hank Marquardt is named copyright holder in `LICENSE` (MIT) and `LICENSE-DOCS` (CC BY 4.0), Elastic Banana as publisher | ☐ yes ☐ no |
| 2 | You hold/are assigned the rights to every file in `doc/release-allowlist.md` (51 runtime files, docs, tests, scripts, generated portraits) | ☐ yes ☐ no |
| 3 | No external collaborator, employer or contractor holds rights; note any AI-work rule you want recorded | ☐ yes ☐ no |
| 4 | MIT (code) + CC BY 4.0 (docs) with the stated exclusions is approved as written | ☐ yes ☐ no |
| 5 | You hold no PetFinder.my derivative weights/embeddings needing separate permission | ☐ yes ☐ no |
| 6 | The name PawDividend, Elastic Banana brand and `pawdividend.elasticbanana.com` may be used publicly | ☐ yes ☐ no |
| 7 | Research notebooks and `artifacts/public/` aggregates may be published with the code | ☐ yes ☐ no |

When all seven are ticked, append the dated approval line to `doc/contributor-provenance.md` and run `doc/private-push-runbook.md`.

## B. New authorizations requested in Phase 2F (not covered by earlier architectural approval)

| # | Authorization requested | Cost / effect | Decision |
|---|---|---|---|
| B1 | **Initial private GitHub push** of `main` to `hmarquardt/pawdividend` (repository created Private, empty) | none; repository stays private | ☐ approve ☐ decline |
| B2 | **Cloudflare provisioning** on the existing Elastic Banana account: deploy Worker `pawdividend` (Python Workers + SQLite Durable Objects), `CLOUDFLARE_API_TOKEN`/`CLOUDFLARE_ACCOUNT_ID` available to CI or your session | Workers paid plan **US$5/month** + Durable Object SQLite usage; expected at/near minimum for ~5 judges. No D1, KV, R2, Containers | ☐ approve ☐ decline |
| B3 | Attach custom domain `pawdividend.elasticbanana.com` (Cloudflare dashboard; DNS record and certificate created by the dashboard) | no incremental cost | ☐ approve ☐ decline |
| B4 | **Public sandbox deployment** and sharing the URL with judges/reviewers | public simulation-only workspace; live payments and official receipts remain locked | ☐ approve ☐ decline |
| B5 | Enable the gated CI job: GitHub repo variable `PAWDIVIDEND_DEPLOY_ENABLED=true` + secrets `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID` | none until dispatched | ☐ approve ☐ decline |

## C. Existing Phase 2D items still open

| # | Item | Decision |
|---|---|---|
| C1 | Save the five official Kaggle pages into `research/competition-official/` (signed-in browser) and run `scripts/36_verify_competition_archive.py` | ☐ done ☐ later |
| C2 | Confirm competition rule conflicts R1 (one submission vs five/day) and R16 (winner agreement) | ☐ done ☐ later |
| C3 | Run `doc/physical-device-acceptance-checklist.md` on the Pixel 9a + desktop browser and sign | ☐ done ☐ later |
| C4 | Kaggle notebook restart-and-run, 3-minute video, final write-up, submission (each separately approved) | ☐ later |

## D. What I will do once B1–B4 are approved

1. Push `main` privately, set the deploy variable/secrets if you provide them to CI, deploy the Worker, attach the domain, verify `/version.json` commit, TLS and security headers.
2. Re-run `scripts/40_workers_runtime_validation.py` against `https://pawdividend.elasticbanana.com`, then perform one real `cf durable-objects export` and restore it into standalone SQLite (`doc/data-portability.md`).
3. Send you the live URL together with the four-persona browser/mobile results and the export verification.
