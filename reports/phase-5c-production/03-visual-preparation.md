# 03 — Visual production preparation (Phase 5C)

**Status:** representative stills and evidence-backed chart plates are prepared in the isolated workspace `/Users/hmarquardt/pawdividend-video`. **No full film was rendered; no mockups were used for product screenshots.** All product stills are composed from real live captures of https://pawdividend.elasticbanana.com.

## 1. Evidence-backed research chart plates

All plates are 1920×1080 PNG, generated from aggregate evidence JSON copied into `~/pawdividend-video/production/evidence/` (no restricted PetFinder.my records or identifiers). Each plate carries its evidence class and scoping caveat **on the image** and in `out/manifests/research-graphics-manifest.json`.

| Plate (in `~/pawdividend-video/out/stills/`) | Evidence class / on-image tag | Key numbers | Source |
|---|---|---|---|
| `chart-v01-observed-records.png` | **OBSERVED** · historical records · restricted data not shown | 14,993 listings · 9,912 images · 163,853 Austin episodes · 2,207 validated pairs | hypothesis register; Austin validation report; linkage report |
| `chart-v03-observed-h1.png` | **OBSERVED** · historical snapshot · grouped holdout n=3,005 | A6 QWK 0.4150 · Class-4 AUROC 0.7746; baselines QWK 0 / AUROC 0.5000 | `adoption_experiments.json` |
| `chart-v04-v05-observed-engagement.png` | **OBSERVED** · historical snapshot · n=1,983 holdout | embeddings RMSE 18.19 vs mean 20.73; 12 flags 20.76 (failed gate 19.09) | `pawpularity_experiments.json` |
| `chart-v06-observed-null-targeting.png` | **OBSERVED** · randomised holdout n=10,017 · all Holm p=1.0 | dot-and-whisker across policies around zero; “donor-targeting ML removed” | `causal_fundraising.json` |
| `chart-v06b-estimated-counterfactual.png` | **ESTIMATED** · counterfactual under tested assumptions — not a universal or causal conclusion | $1,657 direct · $1,694 1:1 · $1,731 reversion · $1,156 retained | `causal_fundraising.json` |
| `chart-v07-synthetic-allocation.png` | **SYNTHETIC** · 40% budget simulation · 0 overspend · not a measured fundraising lift | 17.66% popularity-first vs 97.57% documented-care; Gini 0.7982 → 0.7439 | `allocation_sim.json` |
| `chart-v08-derived-advisory-comparator.png` | **DERIVED** · City of Austin public-domain data · not a Malaysian probability · never decides funding | AUROC 0.7372 · Brier 0.2050 unseen; baselines shown; per-species caveat (cat 0.753 pred vs 0.624 obs) | `phase2c_advisory_model_benchmark.json` |

**Tag verification (`out/manifests/research-graphics-manifest.json`):** `passed: true`; distinct classes present = **OBSERVED, ESTIMATED, SYNTHETIC, DERIVED**; all four classes are visually distinguished by label and colour, and the counterfactual plate adds an explicit “not a universal or causal conclusion” line.

## 2. Representative composed still frames (owner review)

| Still (in `~/pawdividend-video/out/stills/`) | Type | What it shows |
|---|---|---|
| `still-01-opening-title.png` | composite (AI-generated Teko portrait + typography) | Opening title “Care, not popularity.” with AI-generated-image label |
| `still-05-mechanism-flow.png` | motion-graphic plate | Documented need → operator approval → capped 1:1 pool → designated gift → audited ledger; consent-reversion branch; “simulation only” |
| `still-06-live-donor-match-preview.png` | **live product still** | Real checkout match preview for Kopi (Fictional), RM 50 + sponsor match, lower-third “LIVE SIMULATION” |
| `still-07-live-receipt.png` | **live product still** | Real simulated receipt; personal gift and sponsor-matched lines; watermark |
| `still-08-live-advisory-comparator.png` | **live product still** | Real rescuer preview showing documented-care signal and the advisory comparator sentence; metric strip from benchmark artifact |
| `still-09-live-operator-reconciliation.png` | **live product still** | Real operator reconciliation PASS with MYR + USD |
| `still-10-closing-endcard.png` | composite | End card: URL, MIT/CC BY, simulation-only line, AI-image disclosure |

Every composite is 1920×1080 and listed in `out/manifests/representative-stills-manifest.json` (SHA-256 + live source path for live-product stills).

## 3. Live product capture (real UI only)

- **Tool:** `~/pawdividend-video/scripts/capture_live_stills.py` (Playwright Chromium, 1920×1080, fresh workspace, adapted from the proven production acceptance flow).
- **Result:** **14/14 checks passed**; **7 real screenshots** in `out/stills/live/`: donor needs grid, donor match preview, donor receipt, sponsor direct-grant preview, rescuer advisory comparator, operator reconciliation PASS, operator pending blocked organisation.
- **Manifest:** `out/manifests/live-stills-manifest.json` — captures live `/api/health` (`sandbox_simulated_only`, `live_fundraising_enabled: false`), `/version.json` commit `66a73a145aa8…`, required-text assertions and no page errors.
- **Observed live detail (not changed):** selecting a bundled portrait returned HTTP 400 (“Select a bundled synthetic portrait.”) on the deployed revision; the capture used the genuine **No photo** path so the documented-care signal (83%) and advisory comparator rendered without fabrication. The application was **not** modified; this is recorded for the owner/pre-submission check. The still is an authentic live state, not a mockup.
- **Product text captured verbatim:** “Advisory comparator (Austin, TX comparison data): Typical range (Austin comparator) — about 76% adopted within 30 days. Research comparison only: it never sets eligibility, priority or funding.”

## 4. Asset manifest and provenance

- Asset manifest: `~/pawdividend-video/out/manifests/asset-manifest.json` — 18 entries copied read-only from the application repository: `hero-cat.png`, `social-card.png`, and 16 AI-generated fictional portraits with SHA-256 and provenance note.
- No real pets, no third-party photographs, no stock footage, no external fonts or icons are used. All AI-generated portraits carry the “AI-generated image of a fictional animal” disclosure in composed frames and must carry it in every video shot.
- Revised production script and storyboard: `~/pawdividend-video/production/script.md` and `storyboard.md` (identical copies in `reports/phase-5c-production/01-revised-narration.md` and `02-revised-storyboard.md`).

## 5. Production capture plan (next phase)

- Use the revised shot list in `02-revised-storyboard.md`; live-demo clips are `C-01`…`C-05` with sub-shots for the 73-second demonstration (donor 24 s, sponsor 19 s, rescuer + advisory 21 s, operator 9 s).
- Reuse the proven Playwright capture pattern (cursor overlay, per-clip fresh context, 1920×1080, 30 fps, manifest with health/version/seed fingerprint).
- Capture targets and exact text assertions are specified in `reports/phase-5b-video/05-browser-capture-checklist.md` and the evidence lock (`out/manifests/evidence-lock.json`, 14/14 checks passed: Kopi RM 650 remaining, 3 campaigns, 19 needs, MYR pool RM 1,200 / cap RM 100 / consent on, US consent off, notebook 0.7372/0.2050).
- **No clip recording or full film render was performed in Phase 5C.**

## 6. Remaining visual work after owner selection

1. Author the PawDividend Remotion composition (6-section documentary) using the pinned Remotion version set in `package.json`; the reference TSX is kept under `remotion/reference-dead-reckoning-src/` only.
2. Record live clips per the capture plan; confirm the portrait-select observation is acceptable for the demo path or use the no-photo path on camera transparently.
3. Add motion to chart plates, lower thirds, mechanism flow and consent/ledger graphics; assemble the 2:50 cut.
4. Run final QA (format, loudness, captions, evidence tags, disclosures) before owner review and submission.
