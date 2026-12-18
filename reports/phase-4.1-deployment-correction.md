# Phase 4.1 — Production deployment correction (interactive frontend restored)

**Live:** https://pawdividend.elasticbanana.com/ · **Corrected code revision:** `66a73a1` (Cloudflare Worker version `66fa9bc2-bed4-4300-b47d-1a9a27fa3358`) · simulation-only safeguards, accounting logic, isolation and all Phase 4 design work unchanged.

## Root cause (as identified, confirmed in 20d059f)

`scripts/30_build_release_artifact.py` unconditionally injected `<meta name="pawdividend-static-preview" content="true">` into the generated `dist/index.html`; Cloudflare served that `dist/`; `static/app.js` reads the tag and skipped `bootWorkspace()`, leaving the public site a non-interactive design preview. `scripts/40` only checked HTTP availability and APIs in isolation, so the disconnected frontend went undetected.

## Corrections delivered

1. **Interactive production build is the default; static preview is explicit-only.** `build_dist(destination, *, static_preview=False)` adds the marker only with `scripts/30_build_release_artifact.py --static-preview`. The default build raises if any preview marker were present, and the shipped `dist/index.html` contains **0** occurrences.
2. **Deployment artifact invariant (three layers).**
   - `scripts/30` refuses to emit a production index containing the marker;
   - `scripts/41_stage_cloudflare_worker.py` (`assert_production_dist`) refuses to stage the Worker when `dist/index.html` carries the marker or is missing;
   - `scripts/31_verify_release_candidate.py` fails verification for a marker-bearing dist.
   Helper: `pawdividend.config.index_has_static_preview_marker`.
3. **Service-worker and HTML caching.** Worker `_harden` sends `Cache-Control: no-store, max-age=0` + `CDN-Cache-Control: no-store` for `/`, `/index.html`, `/sw.js`, `/manifest.json`, `/static/app.js`, `/static/styles.css` and all `/api/` responses. Service worker bumped to `pawdividend-sandbox-v3`: network-first with cache bypass (`cache: "no-store"`) for navigations and the app shell, `skipWaiting()` + `clients.claim()`; `app.js` registers with `updateViaCache: "none"`, triggers `registration.update()`, and reloads once on `controllerchange` for returning visitors with an older SW. Verified live: homepage response carries both no-store headers, served HTML has 0 marker occurrences, `/static/sw.js` is v3.
4. **Regression tests** — `tests/test_phase4_1_deploy_artifact.py` (5 tests: default build marker-free; preview only with explicit flag; staging guard rejects preview dist; missing dist rejected; worker/SW/app cache corrections present) plus `tests/test_phase2c_release_and_docs.py` updated to assert the marker is **absent** from dist. These fail against deployed revision 20d059f (which produced a marker-bearing default build).
5. **Redeployed** to the existing Worker + custom domain; `/version.json` (no-cache) reports commit `66a73a1…`.
6. **Real Playwright browser acceptance against the public production URL** (`scripts/48_production_browser_acceptance.py`) — not localhost, no mocked APIs, no direct HTTP API calls.

## Production browser evidence (Chromium, public URL)

**38/38 checks passed** — `artifacts/public/phase4_1_production_browser_evidence.json`

| Context | Verified |
|---|---|
| **Fresh desktop (1280)** | workspace initializes (19 animal cards rendered from the API), no preview marker, preview panel hidden, hero heading visible, hero photo rendered (1536px), lazy portrait photo rendered (800px after scroll), navigation across all 5 sections (donor / sponsor / rescuer / operator / research) with `aria-selected` state, simulated checkout → receipt containing “Personal Gift (Donor Receipt Total)” and no official-tax-receipt claim, operator role → reconciliation **PASS** with **MYR + USD** groups, no application console/page errors |
| **Returning browser context (1280, carried cookies/storage)** | workspace initializes, hero + photographs render, all 5 sections navigate, clean console |
| **Fresh mobile (390)** | workspace initializes, hero + portrait render, no horizontal overflow, inline checkout opens from card action, simulated checkout renders receipt, clean console |

Screenshots (actual production captures): `artifacts/public/phase4_production_screenshots/` — `1280-01-donor-hero.png`, `1280-02-donor-cards.png`, `1280-03-sponsor.png`, `1280-05-operator.png` (live PASS ledger with MYR/USD, 19 approved needs), `1280-06-research.png`, `1280-70-receipt.png`, `1280-80-returning-context.png`, `390-01-donor-hero.png`, `390-11-mobile-inline-checkout.png`, `390-12-mobile-receipt.png`.

Note: the only filtered console message is Cloudflare's edge-injected RUM beacon (`static.cloudflareinsights.com`), blocked by the site's own CSP `script-src 'self'`; it is third-party, not application code. No application console or page errors occurred.

## Other verification

| Check | Result |
|---|---|
| Repository test suite (incl. new regression tests) | **134 passed** |
| `dist/index.html` marker count (local build and production) | **0** |
| Live homepage caching headers | `cache-control: no-store, max-age=0`; `cdn-cache-control: no-store` |
| Live `/static/sw.js` | `pawdividend-sandbox-v3` (network-first shell, skipWaiting, clients.claim) |
| `scripts/31_verify_release_candidate.py` | `passed: true` |
| `scripts/44_verify_deployed_revision.py` | **6/6** — no runtime-allowlist file changed after the deployed code commit |
| Safeguards | live payments refused, official tax-receipt toggle refused, `live_fundraising_enabled: false`, workspace isolation unchanged; AWS/Kaggle submission untouched; repository private |

## Scope

Only the deployment/caching defect and its verification were changed. Design, copy, accounting, reconciliation and privacy logic are untouched.
