# Phase 5A — demonstration video narrative and timed storyboard

**Status:** draft for owner review. **Target length: 2:55.** Working limit: **≤ 3:00** from secondary sources; confirm the exact limit on the saved official Submission Requirements page before recording. If the official limit is shorter, use the trim plan in section 6. Nothing is recorded in Phase 5A.

**Recording surface:** live production demo https://pawdividend.elasticbanana.com/ (simulation only; `/api/health` verified 200 on 2026-12-18). Clean browser profile, desktop 1440×900 (record 1080p), browser zoom 100%, notifications off. Synthetic/fictional data only; say so on screen and in voice-over.

## 1. Narrative spine

| Act | Time | Job | Emotional beat | Evidence beat |
|---|---|---|---|---|
| **1 — The wait** | 0:00–0:58 | Make the viewer feel the problem, then show a donor's honest gift | Overlooked animals wait for a viral photo; a donor sees exactly which need and what will be matched | A simulated receipt separates the personal gift from the sponsor match and is watermarked not-for-tax |
| **2 — The proof** | 0:58–2:12 | Show the working product end to end, including the AI boundary | A sponsor chooses the future of unused funds; a shelter registers a fictional animal; a human operator gates the need | Advisory comparator labelled “research comparison only”; unverified organisation blocked; reconciliation PASS across MYR and USD |
| **3 — The evidence** | 2:12–2:55 | Earn trust with numbers and limitations, then a clear call to try it | Open-source, simulation-only, honest about what is not yet proven | Public notebook: AUROC 0.737, Brier 0.205 on unseen animals beside baselines; synthetic 98% vs 18% high-risk coverage; no donor-targeting ML after a null result |

**Emotional rule:** show a real need and a fair process, never a stock sad-animal montage. Every animal on screen is a labelled AI-generated image of a fictional profile.

## 2. Timed storyboard

| Time | Screen / action | On-screen text | Voice-over (spoken) |
|---|---|---|---|
| **0:00–0:18** | Landing page. Hold on the hero, the title **“Care, not popularity.”** and the simulation strip. Slow scroll to the three campaign cards. | `PawDividend — simulation only` · `Fictional animals · AI-generated images` | In Malaysia, a rescue animal's chance often depends on one thing: whether its photo goes viral. Older dogs, medical cases, plain-looking cats wait at the back of the queue. This is PawDividend — a simulated workspace that puts care before popularity, and shows every ringgit. |
| **0:18–0:40** | Donor tab. Show the needs grid ordered by documented care. Click **Support this need** on **Kopi (Fictional) — Hind-limb fracture stabilization surgery**, RM 650 still needed. The mobile-style checkout panel opens. Type `50.00` in the amount field; pause on the **match preview**. Click submit. | `Kopi (Fictional) · RM 650 remaining` · `Match is capped and depends on the pool` | A donor sees approved needs ordered by documented care, not by likes. Kopi, a fictional dog, still needs 650 ringgit for fracture surgery. I give fifty. Before I commit, the app shows exactly what will be matched — capped, and only while the pool lasts. Submitting creates a simulated acknowledgment. |
| **0:40–0:58** | Receipt panel. Slow highlight on `RCPT-SIM-…`, **Personal Gift (Donor Receipt Total): RM 50.00**, the separate **Sponsor Matched Separately** line and the watermark **SIMULATED PROTOTYPE ACKNOWLEDGMENT**. | `Personal gift ≠ sponsor match` · `Watermarked simulation — not valid for tax filing` | Look at the receipt: fifty ringgit personal gift, and a separate fifty ringgit sponsor match. The match is never counted as my donation, and the receipt is watermarked as a simulation — not valid for tax filing. |
| **0:58–1:22** | Switch **Active Role** to Sponsor (Kancil Pet Co. CSR). Show the active campaign **Overlooked Senior & Regional Medical Fund** (RM 1,200 pool, RM 100 cap per gift, reversion consent on). Click **Preview Direct Grant vs Match**; pause on the counterfactual and the consent checkbox. Do not click Reset. | `Sponsor pool: RM 1,200 · cap RM 100/gift · consent ON` · `Direct grant vs match` | A sponsor sees both futures before committing: give directly, or match at one-to-one. The cap bounds every gift. And this consent box decides whether unused money may ever move to other approved needs. If it is left unticked, the unspent pool stays with the sponsor. Our modelled counterfactual suggested matching only beats a direct grant when unused funds actually reach the rescuer. |
| **1:22–1:52** | Switch to **Shelter & Rescuer** (Dr. Siti Care Ops). Use the prefilled fictional profile **Harimau (Demo Fictional)**, dog, 30 months, Penang; click **Create fictional profile**. Pause on the preview: **Documented-care rules signal** and the **Advisory comparator (Austin, TX comparison data)** line with “Research comparison only: it never sets eligibility, priority or funding.” Then submit the prefilled need **Clinic Wound Flush & Antibiotic Course**, RM 350. Switch to **Charity Operator** (Nora Compliance Officer): show the unverified organisation whose Approve is disabled with **“Blocked: verify organisation first”**, then approve Harimau's need. | `Rules decide the need · advisory model only compares` · `Human operator approval required` | A shelter adds a fictional animal. Rules from the documented paperwork score its care need — no model decides that. Beside it sits a separate advisory comparator, trained on public Austin, Texas shelter records. It is clearly labelled research comparison only: it never sets eligibility, priority or funding, and it abstains when inputs are missing. The new need stays hidden until a human operator approves it; an unverified organisation is blocked outright. |
| **1:52–2:12** | Operator tab. Show the KPI row: **RECONCILIATION PASS**, **MYR** block, **USD** block, approved-needs count. Hover **Export Ledger CSV**. | `Double-entry ledger · integer minor units · PASS` | Every simulated gift, match and grant is posted to a double-entry ledger and reconciled in integer cents. PASS means the books re-derive to the same balances across currencies. Export gives an accountant the full trail. |
| **2:12–2:38** | Cut to the notebook (or side-by-side): the results table (LightGBM AUROC 0.7372 / Brier 0.2050 on unseen), Figure 3 reliability/species panel, and the separation print line `Adding an advisory/model score changes the funding allocation: False`. Then cut to the app's **Research** tab allocation comparison. | `Public notebook · hash-checked public data · seed 42` · `AUROC 0.7372 · Brier 0.2050 (unseen)` · `Synthetic simulation: 97.57% vs 17.66% high-risk coverage` | The notebook behind the comparator is public and reruns from hash-checked public data: AUROC 0.737, Brier 0.205 on unseen animals, with a prevalence baseline and a simple age-slash-species score shown beside it. In simulation, documented-care allocation covered about ninety-eight percent of high-risk needs versus eighteen percent for popularity-first. And our research found no reliable gain from donor-targeting machine learning — so we left it out. |
| **2:38–2:55** | End card on the landing page: URL, repository, licences, simulation-only line. | `https://pawdividend.elasticbanana.com/` · `MIT code · CC BY 4.0 docs` · `Simulation only — live fundraising, real payments and official receipts locked` | PawDividend is open source — MIT code, CC BY documentation — simulation only, with real payments, live fundraising and official receipts locked. It runs today. The code, the notebook and the adoption toolkit are in the repository. Care, not popularity. |

## 3. Claims and disclaimer discipline

**Must appear on screen:** the simulation-only banner is already on the page; add a lower-third `Simulation only — no real payments` during the donor/sponsor beats; add `AI-generated image of a fictional animal` when a portrait is shown; label the notebook cut `Public-domain Austin data — not a Malaysian probability`.

**Say, do not imply:** “research comparison only”, “never sets eligibility, priority or funding”, “capped, while the pool lasts”, “simulated acknowledgment”, “modelled counterfactual”, “in simulation”.

**Never say:** that the product raises more donations or adoptions; that it predicts Malaysian adoption; that the model decides funding; that receipts are tax-deductible; that a match is guaranteed; that a charity or shelter has validated it.

## 4. Production checklist

**Before recording**
- [ ] Re-check `/api/health` → 200 and `live_fundraising_enabled: false`; open the live URL in a fresh private window.
- [ ] Confirm the seed walkthrough: Kopi shows RM 650 remaining; Harimau is the prefilled name; the sponsor campaign shows RM 1,200 pool and RM 100 cap.
- [ ] Close all other tabs; notifications off; browser zoom 100%; 1440×900 window; 1080p capture.
- [ ] Prepare the notebook view (results table, Figure 3, separation print line) in a second window or pre-recorded insert.
- [ ] Have the voice-over below in a teleprompter; aim for calm pace (about two words per second).

**During recording**
- [ ] One take per beat; do not click **Reset this workspace** on camera.
- [ ] If a deliberate blocked-approval toast appears, say the operator line; it is expected.
- [ ] Hold each result long enough to read (receipt, match preview, comparator sentence, reconciliation PASS).

**After recording**
- [ ] Check total duration ≤ 3:00 (target 2:55); add English captions; remove any incidental personal data.
- [ ] Upload to YouTube **Unlisted** first; review on mobile and desktop; then set the visibility required by the confirmed official rules at submission.
- [ ] Record the final URL in the owner checklist and paste it into the write-up and judge README.

## 5. Fallback if the live demo misbehaves

- Reload once; workspaces are disposable and reseed from code. If the host is down, record the same beats against a local run (`python scripts/run_pawdividend_app.py`) and add a caption “recorded on a local simulation run”.
- If a beat fails live, cut that shot; the story still works with the donor receipt, sponsor preview, advisory comparator and reconciliation PASS.
- Keep the notebook cut as a pre-recorded insert so evidence does not depend on live network timing.

## 6. Trim plan if the confirmed limit is shorter than 3:00

| Target | Cut order |
|---|---|
| 2:30 | Shorten the sponsor counterfactual beat (keep consent checkbox); drop the Research-tab shot; tighten the opening to 12 s |
| 2:00 | Merge rescuer + operator approval into one 20 s beat; show the notebook metrics as a static card over the app |
| 1:00 | Landing hook (10 s) → donor gift + receipt (20 s) → advisory comparator label (12 s) → reconciliation PASS (10 s) → end card (8 s) |
