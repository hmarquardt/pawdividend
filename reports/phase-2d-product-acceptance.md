# Phase 2D — product acceptance review

Method: `scripts/35_product_journey_review.py` started the application on a temporary database, drove Chromium through four complete personas at 1440×900 and a 412×915 mobile spot-check, saved 17 screenshots and a text observation log under `artifacts/public/phase2d_journey_review/`. I then read the screenshots and text as a first-time user of each persona. One console `400` appeared during the run — the deliberate refusal to approve a need for an unverified organisation (correct behaviour, poor presentation; fixed below).

This review is qualitative and based on observable UI text, not a usability test with real people.

## Persona journeys

### 1. Animal shelter administrator ("Shelter & Rescuer Intake")

| Observed | Verdict |
|---|---|
| After creating a profile the panel showed only `Profile Created (anm_<hex>)` and "Add a funding need for this profile below." The need form is beside it, not below. No value shown for the intake data just entered. | **Friction** — fixed |
| Labels read "Species (Optional for Fallback Test)", "Omit (Trigger Fallback)", "Age Months (Blank = Fallback)", "Target Cost (Minor Units)", "Synthetic Portrait Asset" — implementation vocabulary, not shelter vocabulary. | **Confusing terminology** — fixed |
| Heading said "Rescuer…" although a registered charity shelter uses the same screen. | Minor — fixed |
| Operator approval gate and the "medical care is never penalized" rule were stated clearly. | Good |

### 2. Corporate / individual matching sponsor ("Sponsor Builder")

| Observed | Verdict |
|---|---|
| Preview panel explained direct grant versus 50% match plus automatic reversion with concrete currency amounts before any commitment. | Good |
| Evidence line opened with unreadable internal reference "Phase 0B EXP-008…". | **Jargon** — reworded (still names EXP-008 for traceability) |
| Card showed `[active]`, `[expired_settled]` raw status values in the campaign list, while the donor strip said "Reversion Consent: YES". | **Inconsistent wording** — fixed |
| Default values (Merdeka Fictional Pet CSR, RM 50,000 budget, 21 days) let a sponsor finish in one click without reading help. | Good for demos |

### 3. Prospective donor ("Discover & Donate")

| Observed | Verdict |
|---|---|
| First paint showed a large **"Open a sandbox session"** button even though the session was already open. CSS `.btn { display:inline-flex }` overrode the `hidden` attribute. | **Defect** — fixed in `styles.css` with `[hidden] { display:none !important }` |
| Campaign strip listed the **settled** campaign first, with an empty pool. | **Ordering** — active pools now sort first |
| Need cards read "No portrait" in a large empty frame, species badge "Unspecified", and repeated the sentence "Priority reflects documented welfare needs." on every card. | **Polish** — placeholder now reads "No photo — still ranked on documented care"; missing species reads "Species not recorded" |
| Clicking a card selects it and scrolls to the checkout; amount, live match preview and receipt are all on one screen; receipt states clearly it is simulated and the sponsor match is not part of the donor's gift. | Good — this is the strongest journey |
| No explanation of who receives the money on the landing view; it is implied by "Contributions stay locked to your selected animal/need". | Accepted for a sandbox; covered in the demo script |

### 4. Competition judge

| Observed | Verdict |
|---|---|
| Banner states simulation-only, locked payments and synthetic profiles; tab names are short and role-based. | Good |
| Header role selector was the only way to discover the other three personas; the landing paragraph never mentioned it. | **Discovery gap** — role hint added to the donor sub-heading |
| **The advisory AI comparator was invisible in the UI** — it existed only as an API endpoint. Judges asked to assess "data science and modelling 30%" could not see any model output in the product. | **Material gap** — fixed (see below) |
| Research tab opened with "without touching Phase 0B holdouts" and stress scenarios numbered 1, 2, 3, **5**, and labels `popularity_based`, `hybrid_pareto`. | **Jargon** — subtitle rewritten, scenarios renumbered 1–4, sliders explained in words |
| Operator panel's first pending item was an unverified-organisation demo whose "Approve Need" button only produced an error toast. | **Dead end** — button now disabled and labelled "Blocked: verify organisation first", with a one-line reason |
| "Reset this workspace" is a prominent red button on the operator tab next to Export. | Accepted — it is a sandbox; the demo script points at export, not reset |
| Mobile 412×915: no horizontal overflow; banner, tabs, sponsor form and checkout stack correctly. | Good |

## Targeted changes made

All are presentation or wording changes; **no engine, ledger, eligibility or model logic changed.**

| File | Change |
|---|---|
| `src/pawdividend/static/styles.css` | `[hidden]` rule so hidden controls stay hidden |
| `src/pawdividend/static/app.js` | Advisory comparator result shown after profile creation with band label, 30-day estimate and an explicit "research comparison only" sentence; documented-care rules signal shown beside it; profile id demoted to a muted reference line |
| `src/pawdividend/static/app.js` | Active campaigns sort before settled ones; plain wording for unspent funds; human status labels in the operator campaign list |
| `src/pawdividend/static/app.js` | Unverified-organisation needs show a disabled, explained approve button |
| `src/pawdividend/static/app.js` | Donor card placeholders and missing-species wording |
| `src/pawdividend/static/index.html` | Intake labels, research-tab wording, scenario numbering, slider explanations, role hint |
| `src/pawdividend/app.py` | Sponsor preview evidence sentence rewritten in plain language (still cites EXP-008) |

## What was deliberately not changed

- Seed data, welfare rules, ledger postings, reconciliation, admission limits, model artifact and API contracts.
- No new routes, tabs, forms or settings.
- No attempt to hide the "Reset this workspace" control or the resolved-then-settled demo campaign; both are honest and useful in a walkthrough.

## Residual friction (accepted)

1. The operator demo lists one deliberately unverified organisation and one settled campaign; judges may ask about them. The demo script explains both in one sentence each.
2. Persisted session workspaces make a second visit resume earlier data unless the reset button is used. Documented in the demo plan.
3. The research tab is dense for non-technical judges; the write-up and video summarise it instead of relying on judges reading the chart.

The demonstration scenario built on these journeys is in `reports/phase-2d-demo-storyboard.md`.
