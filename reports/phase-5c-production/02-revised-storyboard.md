# 02 — Revised timed shot-by-shot storyboard (Phase 5C)

**Runtime:** 2:50 (170 s) · **26 shots** · **Format:** 1920×1080, 30 fps, H.264/AAC, `+faststart`.

**Owner-directed balance:** opening + brand 0:00–0:18 · research and negative-result pivot 0:18–0:58 · mechanism 0:58–1:19 · **working product demonstration 1:19–2:32 (73 s, ~43% of the film)** · open-source adoption and closing 2:32–2:50.

**Integrity rule:** every product shot is captured from the live simulation at https://pawdividend.elasticbanana.com in a fresh workspace (`C-01`…`C-05` in `05-browser-capture-checklist.md`). No fabricated screenshots, no mockups. Every fictional portrait carries the AI-generated label. Every research chart carries its `Observed` / `Estimated` / `Synthetic` tag and scoping caveat.

**Keys:** `A-xx` = asset (`06-asset-inventory.md`), `V-xx` = research visual (`04-research-visualizations.md`), `C-xx` = live capture (`05-browser-capture-checklist.md`).

| # | Time | Dur | Section / picture | Motion & transition | On-screen text | VO cue | Evidence / disclosure |
|---|---|---:|---|---|---|---|---|
| 1 | 0:00–0:04 | 4 s | **S1** `A-01` `pet_09_teko.png` (Teko, senior dog) | Slow 4% push-in from black | Lower-corner AI label | — | AI-generated fictional animal |
| 2 | 0:04–0:08 | 4 s | `A-02` `pet_08_laksa.png` (Laksa, black cat) | 0.8 s crossfade | Kicker: “Some animals wait longer than others.” | VO 0:02 → | AI label |
| 3 | 0:08–0:13 | 5 s | `A-03` diptych: `pet_05_durian.png`, `pet_10_pandan.png`, `pet_01_bintang.png` | Slow drift | “In Malaysia, an animal’s chance can turn on a photograph.” | VO → | AI labels |
| 4 | 0:13–0:18 | 5 s | `A-04` ink-navy brand card | Title reveal; marigold period at 0:15 | **Care, not popularity.** · “PawDividend — a simulated fundraising workspace” · “Fictional animals · AI-generated images” | VO ends 0:16; 2 s tail | Simulation wording in subtitle |
| 5 | 0:18–0:26 | 8 s | **S2** `V-01` aggregate stat cards | Cards rise 0.4 s stagger | “14,993 listing records” · “9,912 images” · “163,853 Austin episodes” · “2,207 matched image pairs” · footnote sources | VO 0:20 → | Tag: **Observed** historical records; restricted data not shown |
| 6 | 0:26–0:33 | 7 s | `V-02` “Two signals” diagram | Two columns draw; line converges | “History + traits” · “Photograph” → “how long an animal might wait” · “Patterns, not a verdict.” | VO → | Tag: **Observed** historical pattern |
| 7 | 0:33–0:36 | 3 s | `V-02b` provenance split card | Static hold; gentle parallax | “City of Austin — public domain · 163,853 episodes” / “PetFinder.my — restricted · historical snapshots only” · caution chip “Austin is not Malaysia” · “SCI-01: no clean rerun claimed” | — (visual breath) | Scope / limitation card |
| 8 | 0:36–0:43 | 7 s | `V-03` H1 ablation chart | Bars animate to value; A6 highlighted | “Adoption difficulty: QWK 0.4150 · Class-4 AUROC 0.7746” · “baselines shown” | VO 0:36 → | Tag: **Observed** historical snapshot |
| 9 | 0:43–0:48 | 5 s | `V-04` + `V-05` Pawpularity & failed flags | Bars animate; gate line at 19.09 | “Image embeddings: RMSE 18.19 vs 20.73 mean” · “12 photo-quality flags: 20.76 — failed the gate” | VO → | Tag: **Observed**; negative result |
| 10 | 0:48–0:53 | 5 s | `V-06` donor-targeting null | Dot-and-whisker around zero; stamp “removed from the product” | “No learned policy beat fixed 1:1 · all Holm p = 1.0 · n = 10,017” | VO → | Tag: **Observed**; 2005 US direct mail, not Malaysian donors |
| 11 | 0:53–0:58 | 5 s | `V-06b` counterfactual bars | Four bars settle; retained bar highlighted | “$1,657 direct · $1,694 1:1 · $1,731 reversion · $1,156 retained” · box: “**Estimated counterfactual under tested assumptions — not a universal or causal conclusion**” | VO ends 0:58 | Tag: **Estimated** (bold qualifier) |
| 12 | 0:58–1:04 | 6 s | **S3** Chapter card “The mechanism” + `A-05` five-node flow | Nodes draw left→right | “Need → Operator approval → Capped 1:1 pool → Gift → Ledger” | VO 0:59 → | Simulation framing |
| 13 | 1:04–1:12 | 8 s | `A-06` documented-care panel (UI vocabulary) | Slow pan over category/urgency/evidence chips → signal | “Documented care — not popularity.” · “Category · urgency · evidence” · “Reviewed by a person” | VO → | Matches live UI wording |
| 14 | 1:12–1:19 | 7 s | `A-07` consent reversion + `A-08` ledger | Checkbox toggles; two branches; ledger lines balance | “Consent recorded before the campaign” · “Unused funds: return to sponsor / grants to approved needs” · “Every posting balances · integer minor units” | VO ends 1:19 | Fictional illustration; no real money |
| 15 | 1:19–1:26 | 7 s | **S4** `C-01a` LIVE donor landing → needs grid | Real cursor glide; scroll to Kopi card | Lower third: “**LIVE SIMULATION — no real payments**” · “Kopi (Fictional) — Hind-limb fracture stabilization surgery · RM 650 remaining” | VO 1:20 → | Actual production UI; simulation banner visible |
| 16 | 1:26–1:34 | 8 s | `C-01b` checkout + match preview | Click **Support this need**; type `50.00`; hover preview | “Your RM 50 + RM 50 sponsor match while the pool lasts” | VO → | Live API response |
| 17 | 1:34–1:43 | 9 s | `C-02` simulated receipt | Submit; hold; highlight Personal Gift and Sponsor Matched line | “Personal Gift (Donor Receipt Total): RM 50.00” · “Sponsor Matched Separately” · watermark · “Not valid for tax filing” | VO ends 1:41; 2 s hold | Actual watermarked simulation receipt |
| 18 | 1:43–1:52 | 9 s | `C-03a` SPONSOR tab: active MYR campaign → Preview Direct Grant vs Match | Switch role; open Sponsor; click preview; hold counterfactual | “Pool RM 1,200 · cap RM 100/gift · 1:1 · consent ON” · “Direct grant vs match” | VO 1:44 → | Live demo; fictional sponsor |
| 19 | 1:52–2:02 | 10 s | `C-03b` consent checkbox and unused-funds explanation | Cursor hovers consent; hold; optional tick/untick demonstration only if live | “Consent = can unused funds become grants to other approved needs?” · “Unticked → returns to sponsor” | VO ends 1:59; 3 s hold | Matches product rule; no narration claim overreach |
| 20 | 2:02–2:10 | 8 s | `C-04a` RESCUER tab: create **Harimau (Demo Fictional)** | Role switch; click create; preview panel appears | “Documented-care rules signal” · “Human review required” | VO 2:03 → | Actual live preview |
| 21 | 2:10–2:19 | 9 s | `C-04b` advisory comparator panel + `V-08` metrics overlay | Zoom/overlay on comparator line; metric strip enters from right | “**ADVISORY COMPARATOR (Austin, TX comparison data)**” · “Research comparison only: it never sets eligibility, priority or funding.” · “AUROC 0.7372 · Brier 0.2050 · unseen animals · baselines shown” · “Austin, Texas public-domain data — not a Malaysian probability” · “Abstains when species or age is missing” | VO → | **Derived** result; geographic limitation and separation stated |
| 22 | 2:19–2:23 | 4 s | `C-04c` submit need for operator approval | Click **Submit Need**; success feedback | “Clinic Wound Flush & Antibiotic Course · RM 350 · pending approval” | — | Live demo; fictional need |
| 23 | 2:23–2:27 | 4 s | `C-05a` OPERATOR tab: unverified organisation blocked | Role switch; scroll pending list; show disabled button | “**Blocked: verify organisation first**” | VO 2:24 → | Live validation of verified-org gate |
| 24 | 2:27–2:32 | 5 s | `C-05b` approve need → reconciliation PASS → export | Click Approve; hold on KPI row; hover Export Ledger CSV | “**RECONCILIATION PASS**” · “MYR + USD” · “Export ledger” | VO ends 2:30 | Actual live reconciliation; simulation only |
| 25 | 2:32–2:40 | 8 s | **S5** `A-09` montage: Bintang, Kopi, Teko | Three slow crossfades; warm | “Open source · MIT code · CC BY 4.0 docs” · “Adoption Toolkit for shelters and charities” · “Simulation only” | VO 2:33 → | AI labels retained |
| 26 | 2:40–2:50 | 10 s | `A-10` end card | Fade to ink navy; title, URL, licence, disclosures; 1.5 s music tail | **Care, not popularity.** · `pawdividend.elasticbanana.com` · “Simulation only — no real payments or official tax receipts” · “AI-generated images of fictional animals” · repo/notebook/video placeholders | VO ends 2:48 | Full disclosures |

## Timing summary

| Section | Window | Shots | Notes |
|---|---|---|---|
| 1 Opening / brand | 0:00–0:18 | 1–4 | Emotional, restrained; no narration after 0:16 |
| 2 Research / negative pivot | 0:18–0:58 | 5–11 | Every chart tagged; counterfactual explicitly **Estimated** and qualified |
| 3 Mechanism | 0:58–1:19 | 12–14 | Explains care → approval → pool → gift → ledger → consent |
| 4 Working product | 1:19–2:32 | 15–24 | **73 s live demo**; donor, sponsor, rescuer + advisory AI, operator |
| 5 Adoption / closing | 2:32–2:50 | 25–26 | Licences, toolkit, disclosure, tagline |

**Balance check:** 73 s of live product + 14 s of mechanism motion graphics give the working application and money flow the largest share; research receives 40 s with visible evidence tags; opening and closing retain the restrained “Care, not popularity.” identity.
