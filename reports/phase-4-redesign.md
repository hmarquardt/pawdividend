# Phase 4 — “Care, not popularity.” redesign (revised candidate for owner approval)

**Status: revision 2 — candidate only, NOT deployed.** Live production remains revision `82ba282` (Phase 3 closeout). Repository private; candidate commit `2153a90` on `main`. Evidence screenshots: `artifacts/public/phase4_screenshots/` (27 PNGs). Layout audit: `artifacts/public/phase4_redesign_audit.json`. No backend/financial/storage change in this revision (the earlier display-only `animal_image_filename` / `animal_species` projection from revision 1 stays).

## Revision history

| Rev | Outcome |
|---|---|
| 1 (`8febf7a`) | **Not approved for deployment.** Procedural vector art, boxed hero, dark header and mobile catalogue-scrolling checkout did not match the approved photographic concept. Operator dashboard, loading/error states and functional work retained. |
| 2 (`2153a90`) | Photographic concept implemented: AI-generated black-cat hero as an immersive full-bleed hero, photorealistic AI-generated fictional animal portraits, light compact header, wrapping navigation, mobile inline checkout, conventional checkboxes. Not yet deployed. |

## 1. What changed in revision 2 (owner corrections)

| Correction requested | Delivered |
|---|---|
| Use the supplied black-cat hero artwork; immersive hero, not a boxed image | Hero rebuilt as a full-bleed section: text column on paper at left, photograph bleeding to the right edge on desktop and edge-to-edge 3:2 on mobile; border/frame removed; small overlaid caption “**AI-generated image** of a fictional animal — not a photograph of a real pet.” Image: `src/pawdividend/static/hero-cat.png` (1536×1024, generated with OpenAI `gpt-image-2`: emerald eyes, marigold rim light, ink-navy negative space). |
| “Care, not” ink navy, “popularity.” marigold | `<h1><span class="hl-ink">Care, not</span> <span class="hl-marigold">popularity.</span></h1>` — ink navy `#101b2e`; marigold rendered as the accessible deeper marigold `#b0700d` on the light column (bright `#e8a334` used on accents and on the dark social card). |
| Replace procedural portraits with distinct photorealistic AI-generated fictional animals; preserve no-photo cases | All 16 `demo_images/pet_*.png` regenerated (800×600, 800×600 crop of 1024×1024, `gpt-image-2`), each a distinct animal matching its profile (senior kampung dog with greying muzzle, cream tabby kitten, black shorthair, three-legged terrier, ginger tabby, blue-grey cat, etc.). Prompts/model/SHA-256 per file: `research/ai-imagery-prompts.json`, reproducible via `scripts/47_generate_ai_imagery.py`. Needs without an image keep the “no illustration supplied” placeholder. |
| Compact, light-coloured header | White header (`--surface`), navy mark and title, small muted sub-line “Care, not popularity. · simulated”, inline 44px role select, thin bottom rule. No dark navy bar. |
| Mobile: checkout immediately accessible from selected card, no catalogue scroll | On ≤860px, tapping **Support this need** moves `#donor-checkout-aside` directly under that card with a **Close** button (returns it to desktop placement); the panel scrolls into view at the card. Screenshot `390-11-mobile-inline-checkout.png`. Desktop split layout unchanged. |
| Fix navigation clipping; all sections discoverable | Tab nav wraps (`flex-wrap: wrap`, no horizontal scroll, no header overflow clipping); all five tabs visible from 320px up. |
| Conventional checkboxes in accessible touch targets | Custom 20×20 painted checkbox (`appearance:none` + `::before/::after`) drawn inside a 44×44 hit area. |
| Clear simulation disclosure; label generated imagery as fictional | Marigold simulation strip stays first on every screen; every portrait carries an “AI-generated · fictional” tag and `alt` text “AI-generated image of … — fictional demonstration profile”; line above the grid: “Every animal profile here is fictional, and every image is AI-generated.”; hero caption repeats it. |
| Preserve currency-grouped operator dashboard | Unchanged: single KPI panel with PASS status, **MYR** and **USD** blocks, right-aligned nowrap tabular values, approved-needs count; same at every revision. Loading / error-recovery / static-preview states also retained. |

## 2. Imagery provenance

- Model: OpenAI Images `gpt-image-2`; one hero (1536×1024) and 16 portraits (1024×1024 → 800×600 PNG). Generation requires `OPENAI_API_KEY`; existing files are skipped on re-run. Prompt manifest committed as `research/ai-imagery-prompts.json`.
- All animals are fictional AI generations; no real pets, shelters or donors are depicted, and no third-party photographic licences are involved. The no-photo demonstration cases remain deliberately image-less.
- Brand framing assets rebuilt from the hero (`scripts/45_generate_brand_v2.py`): 1200×630 social card, 192/512 icons; meta/OG titles, description, theme colour and favicon updated to the new identity.

## 3. Verification (revision 2)

| Check | Result |
|---|---|
| Elastic Banana `web_standard_check check-build --browser` | **PASS — 0 errors, 0 warnings** (44px tab/select targets, contrast, 320px overflow, body font size all clean) |
| Screenshot matrix at 390 / 768 / 1280 / 1920 | 27 PNGs incl. loading, error and mobile inline-checkout states; **no horizontal overflow, 0 controls < 40px, 0 console errors** |
| Independent browser harness (`scripts/25`) | **17/17** (mobile + desktop journeys, layout, ARIA, cookie checks) |
| Repository suite | **129 passed** (after fixing a leak-scanner false positive: phone-like digit run inside SHA-256 manifest hashes; boundaries now require non-alphanumeric) |
| Git | private repository, clean at `2153a90`, audit 0 findings |

## 4. Files touched in revision 2

`src/pawdividend/static/{index.html,styles.css,app.js,hero-cat.png,social-card.png,icon-192.png,icon-512.png,demo_images/pet_*.png}` · `src/aifurgood/governance.py` (false-positive boundary only) · `scripts/45_generate_brand_v2.py` (social card/icons from hero) · `scripts/46_redesign_screenshots.py` (+ mobile inline checkout capture) · new `scripts/47_generate_ai_imagery.py` · new `research/ai-imagery-prompts.json` · screenshots + audit JSON · this report. No financial, storage, research-result or regulatory code changed.

## 5. Approval gate

Review `1280-01-donor-hero.png`, `1920-01-donor-hero.png`, `390-01-donor-hero.png`, `390-11-mobile-inline-checkout.png`, `1280-02-donor-full.png` and `1280-05-operator.png`. On approval the candidate is deployed with the standard process (build `dist/` with the new commit, `npx wrangler@4.175.0 deploy`, live validation 25/25, `scripts/44` revision verification). **Nothing has been deployed for Phase 4.**
