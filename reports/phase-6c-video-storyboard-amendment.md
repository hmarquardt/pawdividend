# Phase 6C — video storyboard amendment (Care Runway Planner)

**Status:** preproduction amendment only. No final video rendered, no narration synthesized, no music purchased; production remains paused at the owner creative/soundtrack gate. This amendment updates the approved Phase 5C 2:50 storyboard (`reports/phase-5c-production/02-revised-storyboard.md`) so the **ML-powered Care Runway Planner** appears as a central product capability alongside the accountability story. Runtime stays **2:50 (170 s)**; the established “Care, not popularity.” identity, AI-image disclosures and evidence tags are preserved.

## 1. Narrative additions (VO lines)

Use these lines inside the research and product sections (short, plain language; technical detail stays on screen):

- **Research beat (0:43–0:51):** “We trained a care-duration model on public shelter records from three US cities — Austin, Long Beach and Louisville. It beat a simple baseline: adoption by 84 days, AUROC 0.815 against 0.576; duration error 16.9 days against 21.7. On a fourth shelter it held up; on a very different one, Dallas, it did not — so we say so.”
- **Product beat — complete inputs (2:06–2:17):** “A rescuer answers five intake questions and types their own daily cost — here, RM 25 a day. The model estimates 14 days to an 80th-percentile buffer, so the suggested target is 14 times RM 25: RM 350. The rescuer can accept it, edit it, or ignore it.”
- **Product beat — responsible abstention (2:17–2:27):** “When key inputs are missing, the planner says so. It refuses to recommend a model target; it shows how much plausible answers change the number, and offers plain manual budgeting: choose your own care days times your daily cost.”

## 2. Timed shot changes (replaces shots 9–10 and 20–22)

| # | Time | Dur | Picture / capture | Motion | On-screen text | VO cue | Evidence / disclosure |
|---|---|---:|---|---|---|---|---|
| 9 | 0:43–0:47 | 4 s | `V-09` Care Runway model vs baseline bars (from `phase6b_release_candidate.json`) | Bars animate; baseline grey | “Adoption by 84 days: AUROC **0.815** vs **0.576** baseline” · “Duration error **16.9 d** vs **21.7 d**” · “Austin · Long Beach · Louisville records — not Malaysia” | VO 0:43 → | Tag: **OBSERVED** validation; pre-registered chrono cohorts |
| 10 | 0:47–0:51 | 4 s | `V-09b` external check card | Two cards; Dallas card desaturates | “Sonoma: Brier 0.123” · “**Dallas: adoption 4.1% predicted vs 39.6% observed — calibration limit**” · “Previously examined domains, not untouched holdouts” | VO → | Honest limitation card |
| 11 | 0:51–0:58 | 7 s | `V-06` donor-targeting null + `V-06b` counterfactual bars (unchanged) | Same as approved | “No learned policy beat fixed 1:1 · removed from the product” · “Estimated counterfactual under tested assumptions” | VO ends 0:58 | Tags unchanged |
| 20 | 2:02–2:10 | 8 s | `C-04a` RESCUER: create **Harimau** with bundled synthetic portrait; preview shows corrected adoption label | Role switch; click create; portrait loads; preview | “Advisory comparator (Austin, TX): about 24% adopted within 30 days — research only” | VO 2:03 → | AI-label portrait; live response; label corrected in Phase 6B |
| 21 | 2:10–2:19 | 9 s | `C-04b` Planner — **complete inputs** → estimate → **Use suggested target** | Fill inputs; click estimate; hold formula; click apply; target fills | “**You supply:** RM 25.00/day” · “**Model estimates:** 14 days × RM 25.00/day = **RM 350.00** suggested target” · “Planning estimate — US shelter data; not a guarantee; never decides eligibility or funding” | VO 2:06 → | Live capture only; formula visible from API fields |
| 21b | 2:19–2:27 | 8 s | `C-04c` Planner — **partial inputs** → sensitivity warning → **manual budgeting** | Clear one field; estimate again; show “No model-generated target recommended”; hold manual formula | “Sensitivity to missing inputs is material — manual target required” · “Manual budgeting: 30 days × RM 25.00/day = **RM 750.00** (no model estimate)” | VO 2:17 → | Live abstention + operator control; no invented inputs |
| 22 | 2:27–2:32 | 5 s | `C-04d` Submit need → operator reconciliation PASS → export | Submit; quick operator hold | “Target accepted or edited by the rescuer — stored verbatim” · “**RECONCILIATION PASS** · MYR + USD” | — | Live demo; simulation only |

All other shots (opening, mechanism, donor, sponsor, operator, closing) are unchanged. If the 8-second addition needs room, shorten shot 18 (sponsor preview hold) by 4 s and shot 19 (consent hover hold) by 4 s.

## 3. Revised timing summary

| Section | Window | Shots | Notes |
|---|---|---|---|
| 1 Opening / brand | 0:00–0:18 | 1–4 | Unchanged |
| 2 Research / negative pivot | 0:18–0:58 | 5–11 | Adds 8 s care-runway validation + Dallas calibration-limit card |
| 3 Mechanism | 0:58–1:19 | 12–14 | Unchanged |
| 4 Working product | 1:19–2:32 | 15–24 | Planner (complete + abstention/manual) adds 8 s; sponsor holds trimmed 8 s |
| 5 Adoption / closing | 2:32–2:50 | 25–26 | Unchanged |

**Runtime:** 2:50 (170 s) unchanged. **Live-capture requirement:** the planner shots must be captured from the deployed production app in a fresh workspace after the Phase 6C deployment, using the actual `pet_01_bintang.png` portrait path and the corrected adoption label; no mockups.

## 4. Capture checklist additions

1. Fresh workspace → RESCUER tab → create animal with **Synthetic Dog Portrait A**; confirm preview shows corrected “adopted within 30 days” wording.
2. Set Species Dog, Age 24, Intake Stray, Condition Normal, Mixed = Yes, Neutered = Yes, daily cost **25.00**; click **Estimate care runway & target**; capture the suggested-target formula line and the **Use suggested target** button.
3. Click the button; capture target field showing 350.00 (35000 cents) and then edit it by hand to show operator control.
4. Re-run with Mixed/Neutered Unknown; capture the “No model-generated target recommended — sensitivity …” message, the sensitivity range, and the manual budgeting formula (30 days × RM 25.00/day = RM 750.00).
5. Change daily cost after a result; capture the stale notice (“Inputs changed — recalculate …”) and hidden recommendation.

## 5. Disclosures retained on screen

- Planning estimate from US public shelter data — **not a Malaysian prediction**, not a guarantee of fundraising coverage, never sets eligibility, priority or funding.
- Operator-supplied daily care cost is visibly separated from model estimates.
- A quantile not reached within the 84-day horizon is shown as “not reached”, never as an exit at day 84.
- Shelter exit (especially transfer) does not necessarily end all care obligations; the model estimates duration from intake, not remaining care time.
- AI-generated fictional animal imagery is labelled; simulation-only wording stays in the closing card.
