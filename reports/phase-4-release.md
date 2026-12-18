# Phase 4 release report — “Care, not popularity.” presentation pass

**Live:** https://pawdividend.elasticbanana.com/ · **Deployed code revision:** `20d059f` (Worker version `5e5ef5ce-97c5-4a55-b248-5678f5d3bbea`) · **Mode:** simulation only (`live_fundraising_enabled: false`). Repository private. No backend engineering, no competition submission.

## Final presentation pass (narrow scope)

1. **Mobile chrome compacted** — at ≤640px the simulation banner is denser (text preserved), the brand row is single-line (subtitle hidden, role label hidden but select keeps its accessible name, 44px target), and tabs wrap into compact 44px rows; `padding-top` on the main container reduced. Alternative header/nav height cut substantially while every section remains visible (no clipping).
2. **Checkbox and multiline-label alignment** — the 20×20 painted checkbox is now anchored to the first text line inside a 44×44 hit area; the donor “require match” label and sponsor consent label use `.checkbox-row` with `<span>` wrapping so wrapped lines align under the text, not under the box; form labels normalised to line-height 1.3.
3. **Empty containers hidden** — restored `.hidden { display:none !important }` and added `:empty` rules for `#receipt-output`, `#annual-stmt-output`, `#reconcile-summary`, `.stack-list`, `.cards-grid`, `.campaign-strip`; empty dashed receipt boxes no longer render in the checkout.
4. **Hero action** — prominent navy **“Explore care needs”** button added under the match equation; anchors to `#needs-grid` with smooth scrolling (works without JavaScript too).
5. **Preserved** — photographic AI hero and portraits, ink navy/marigold typography, light compact header, editorial palette, cumulative loading/error states, and the currency-grouped MYR/USD operator dashboard.

## Verification

| Check | Result |
|---|---|
| Screenshot audit at **320 / 390 / 768 / 1280 / 1920** | regenerated set; **no horizontal overflow, 0 controls < 40px, 0 console errors** (`artifacts/public/phase4_redesign_audit.json`) |
| Elastic Banana `web_standard_check check-build --browser` | **PASS — 0 errors, 0 warnings** |
| Independent browser harness (`scripts/25`) | **17/17** |
| Repository suite | **129 passed** |
| Deployment | `npx wrangler@4.175.0 deploy` → version `5e5ef5ce-…`, custom domain `pawdividend.elasticbanana.com` |
| Production revision | `/version.json` → `20d059f…`, `sandbox_simulated_only` (request with `Cache-Control: no-cache`); `/api/health` → `live_fundraising_enabled: false` |
| Production imagery | `/static/hero-cat.png` 200 (1.36 MB), `/static/demo_images/pet_09_teko.png` 200 (698 KB) |
| Production security | `Set-Cookie … Secure; HttpOnly; SameSite=Lax`, HSTS `max-age=31536000`, `X-Frame-Options: DENY` |
| Live functional validation (`scripts/40 --base-url https://pawdividend.elasticbanana.com --skip-local-export`) | **25/25** — personas, accounting, live-payment refusal, tax-toggle refusal, reconciliation PASS, exports, isolation, five concurrent users (`artifacts/public/phase4_live_validation.json`) |
| Deployed-revision check (`scripts/44`) | **6/6** — deployed code `20d059f` is an ancestor of HEAD; later commits are documentation/evidence only; no runtime-allowlist file changed since deploy |
| Git | private repository; working tree clean after the evidence commit; audit 0 findings |

## Notes / limitations

- Live production browser screenshots were not captured in this run (the capture script exceeded its run window); the local 320–1920 matrix plus the 25/25 live functional validation cover the checks requested. Reviewers can open the live URL directly.
- Existing safeguards unchanged: real payments 422, official tax-receipt toggle 400, live fundraising flag false. Repository remains private; competition submission not attempted.
- Full history: `reports/phase-4-redesign.md` (revision 2, approved) and this release report.
