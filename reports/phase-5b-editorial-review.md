# Phase 5B — independent editorial review

**Date:** 2026-12-18 · **Reviewer stance:** a skeptical competition judge encountering PawDividend for the first time, with the announced rubric in hand (30 modelling · 30 effectiveness · 20 function/experience · 10 cost · 10 write-up/video — provisional until the official Evaluation page is saved). **Scope:** Phase 5A write-up, notebook, judge-facing README, rubric assessment and Adoption Toolkit. Feature freeze respected; no application code changed.

## 1. Verdict in one paragraph

The submission is **credible and unusually honest**, and the strongest thing about it is not a model score — it is the visible chain from a negative research result to a safer product design, plus a working simulation whose money logic reconciles. A first-time judge will believe the team knows what it does **not** know. The weakest points are equally clear: no measured real fundraising, an Austin model that is not Malaysian, an official AI-eligibility question that is still unverified, and a few places where the Phase 5A writing told the story more modestly than the evidence allows (or compressed the mechanism until it sounded generic). The revisions below fix the writing; the residual weaknesses are structural and are disclosed rather than papered over.

## 2. What a judge sees in the first 60 seconds (before revisions)

- The opening problem was clear but slightly abstract (“a rescuer… waits for luck”). It did not yet put a specific, dignified image and a specific institutional gap together.
- The 60-second path in the judge README worked, but the reader had to scroll past several sections before reaching “what is real vs simulated vs AI”.
- The write-up mentioned the negative result, but buried it inside a dense research paragraph; the “why this changed the design” link was not as sharp as the evidence deserves.
- The notebook was strong and genuinely reproducible; one explanatory sentence about a baseline was **wrong** (see §4), and the per-species calibration weakness was visible in the table but not stated.
- The Adoption Toolkit was practical; an operator had to read several documents to find “what do I get / what must I supply / what does it cost”.

## 3. Findings by artifact, and revisions applied

### 3.1 Competition write-up (`reports/phase-5a-final-writeup.md`)

| # | Finding | Severity | Revision applied |
|---|---|---|---|
| W1 | Opening needed more human specificity and less generic “luck” framing | Medium | Rewrote the problem around a concrete, restrained image (a photogenic puppy shared; an older dog, a plain-looking cat or a medical case at the back of the feed) and the practical gap: sponsors cannot see the bills; donors cannot verify a match; rescuers have only a transfer screenshot. No melodrama, no invented statistics |
| W2 | Research findings were compressed | High | Turned the research into four explicit findings with evidence language: donor-targeting null (all Holm p = 1.0, n = 10,017), reversion counterfactual ($1,657 / $1,694 / $1,731 / $1,156), historical adoption-difficulty & Pawpularity snapshots (QWK 0.4150, AUROC 0.7746; 12 flags failed), synthetic allocation (97.57% vs 17.66%). Kept the SCI-01 limitation verbatim in substance |
| W3 | “Where AI provides value” risked sounding like a disclaimer rather than a contribution | High | Reframed as a deliberate split: rules + human approval decide money; the advisory comparator is a real, validated, calibrated, abstaining model shown in the product and reproduced in a notebook; added pure-Python/parity facts and the notebook separation assertion |
| W4 | Mechanism link between documented care, capped match, consent reversion and rotation penalty needed to be tighter | Medium | Added a dedicated “Documented care, sponsor matching and equitable allocation” section that states the flow and the equity mechanism; tied the synthetic result to it and labelled it as simulation, not measured lift |
| W5 | Demonstration credibility needed the hard numbers | Medium | Added 38/38 production browser checks, 25/25 live validation (including 422/400 refusals), 12 fault-injection tests and the disposable-workspace admission caps |
| W6 | Adoption paragraph was thin for a charity/shelter reader | Medium | Added concrete toolkit scope (nine parts + printable PDF), Cloudflare/container paths, and the operator-ownership boundary |
| W7 | Cost section needed the compute-vs-labour distinction without jargon | Low | Made explicit: pure Python ~0.04 ms, no GPU; ≈ $1.26/month compute at 1,000 active users; honest $137/$85 operating view and the $119/$67 gap; estimates not forecast |
| W8 | Length: Phase 5A was 1,466 words — under the 1,500 limit but with no safety margin | Medium | Tightened to **1,340 words** under the project word regex (target 1,250–1,350) while adding the substance above |

**What was deliberately not added:** no claim of measured donation, adoption or welfare improvement; no implied “AI predicts”; no “official receipt” language; no claim of a clean Phase 0B rerun.

### 3.2 Reproducible notebook (`notebooks/phase_5a_competition_notebook.ipynb`)

| # | Finding | Severity | Revision applied |
|---|---|---|---|
| N1 | “The gap over the age/species score is modest” was factually wrong: that baseline is near chance (AUROC 0.4946–0.5077); the informative simple comparison is logistic regression | **High** | Corrected the Figure 1 note: baselines shown; age/species near chance; tree improves over logistic (0.6433 → 0.7372 AUROC; 0.2322 → 0.2050 Brier; forward 0.6452 → 0.7372 / 0.2305 → 0.2042) |
| N2 | Per-species over-prediction for cats was visible in the table but not called out | Medium | Added to “Reading these numbers honestly”: cats mean prediction 0.753 vs observed 0.624; dogs 0.629 vs 0.593; recalibrate locally before operational use |
| N3 | A judge needs quick answers to the obvious adversarial questions | Medium | Added markdown cell “Short answers for a skeptical judge” (protocol fixed before fit; tree vs simple model; where AI is used; not Malaysian; does not reproduce Phase 0B) |
| N4 | “Supported on public data” should mention the logistic comparison and caveat | Low | Updated the summary paragraph accordingly |

**Not changed:** protocol, splits, fingerprints, seed, baselines, metrics, figures, or the separation check. The notebook stays output-free in git (matching convention); local execution validation is recorded in `artifacts/public/phase5a_notebook_validation.json`.

### 3.3 Judge-facing README (`reports/phase-5a-judge-readme.md`)

| # | Finding | Severity | Revision applied |
|---|---|---|---|
| R1 | The first screen should deliver understanding in under a minute | High | Added a single “60-second version” line at the top (open demo → give RM 50 to Kopi → read receipt → see Reconciliation PASS → open the notebook); moved “Why this exists” above the step list |
| R2 | A judge should not have to guess what is real vs simulated vs AI | High | Added a three-row table: Working product · Simulated · AI (advisory only), plus research-only row; added “What we do not claim” section |
| R3 | Evidence table lacked the test suite count and starting links | Medium | Added **134 passed**, 12 fault-injection tests, and a “starting points” line linking write-up, hypothesis register, model card, toolkit and review gate |
| R4 | Adoption value for a charity was implicit | Low | Added “Take it and adapt it” paragraph with licences, toolkit and operator boundary |

### 3.4 Rubric assessment (`reports/phase-5a-rubric-review.md`)

| # | Finding | Severity | Revision applied |
|---|---|---|---|
| U1 | The assessment had no concise adversarial-question bank | Medium | Added §7 “Phase 5B addendum — skeptical judge questions and prepared answers” (11 Q&As, each with evidence + limit) |
| U2 | Risk of implying an official score | Low | Kept the explicit caveat that the weights are secondary and the rating is the judges’ decision; no self-score is claimed |
| U3 | “AI must do meaningful work” remains the largest eligibility/scoring risk | High | Made it explicit in the addendum and in the owner checklist; no invented requirement |

### 3.5 Adoption Toolkit (`doc/adoption-toolkit/`)

| # | Finding | Severity | Revision applied |
|---|---|---|---|
| T1 | Too many documents before an operator sees “what it costs and what I must own” | Medium | Added an **“At a glance”** table to the toolkit README (what you get / what you must supply / what it costs / what it does not do / where to start) |
| T2 | Quickstart jumped straight to commands | Medium | Added **“Before you start — four decisions”** (named operator, legal entity/currency, pilot scope, small sponsor pool) plus the reference simulation link |
| T3 | The independent-rescuer route needed to be unmistakable | Medium | Added an **“Independent rescuers”** section to the operator implementation guide (verified partner charity route; legal/receipting responsibility; currency/jurisdiction match) |
| T4 | Operators need to know what to record in a first pilot | Low | Added a **“Two-week pilot scorecard”** to the operator guide (needs documented, approval latency, pool close reasons, reconciliation results, sponsor answer) |
| T5 | Printable PDF had to reflect the revised documents | Low | Rebuilt with `scripts/34_build_adoption_toolkit_printable.py` — HTML 43,540 B; PDF 228,660 B |

## 4. Claims audit (selected claims → evidence)

| Claim used in the revised artifacts | Evidence artifact / source | Tag | Note |
|---|---|---|---|
| 14,993 PetFinder.my listing records; 9,912 Pawpularity images; 163,853 Austin episodes | `research/hypothesis-register.md`; `reports/austin-external-validation-report.md` | observed | Aggregate counts only; no restricted records shown |
| A6 QWK 0.4150 [0.3658,0.4664], Class-4 AUROC 0.7746 [0.7486,0.7979] | `adoption_experiments.json` (`models_and_ablations.A6_full_with_emb_lgbm_ordinal.holdout`) | observed | Grouped holdout n=3,005 across 5,558 components |
| ConvNeXt-Tiny ridge RMSE 18.1927 [17.4860, 18.8901]; constant mean 20.7307; 12 flags 20.7557 | `pawpularity_experiments.json` (`exp005.models`) | observed | Historical snapshot; failed gate |
| Donor targeting: all Holm p=1.0 on n=10,017 holdout; MDE 1.015 pp | `causal_fundraising.json`; `reports/causal-fundraising-report.md` | observed | 2005 US direct mail; underpowered for heterogeneity |
| Direct $1,657.24 / 1:1 $1,694.38 / reversion $1,731.47 / retained $1,155.82 per 1k | `causal_fundraising.json` (`direct_grant_counterfactuals`) | estimated | Depends on assumptions; labelled |
| Synthetic 40% budget: 97.57% vs 17.66% high-risk coverage; Gini 0.7439 vs 0.7982; 0 overspend | `allocation_sim.json` (`budget_scenarios.budget_40pct`) | synthetic | Not a measured fundraising lift |
| Advisory comparator AUROC 0.7372 / Brier 0.2050; forward 0.7372 / 0.2042; parity 1.3e-15; 0.038 ms | `phase2c_advisory_model_benchmark.json`; notebook | derived / observed | Austin data; not Malaysian; per-species over-prediction noted |
| 38/38 production browser; 25/25 live validation; 12 fault-injection; 134 tests | `phase4_1_production_browser_evidence.json`; `phase4_live_validation.json`; `reports/phase-3-closeout.md`; Phase 5A gate | observed | Live demo remains simulation-only |
| Technical hosting ≈ $1.26/month at 1k MAU; expected operating $137.03 / $84.97; gap $119.03 / $66.97 | `efficiency_benchmarks.json`; `phase2c_fundraising_sensitivity.json`; `research/phase-2c-fundraising-economics.md` | estimated / hypothetical | No invoices; labour dominates |

## 5. Residual weaknesses a judge may still press (and the answer)

1. **No measured fundraising or adoption outcome.** We say so in every artifact. Next step is a pre-registered Malaysian charity pilot.
2. **Official AI-eligibility requirement unresolved.** No official text has been saved; the owner checklist tells the owner exactly where to look and how to classify the wording (A/B/C/D). The product is described exactly as it is — advisory AI, rules decide money.
3. **Austin model is not Malaysia.** Labelled everywhere; abstains on missing inputs; never decides money; swap condition is local data + local consent.
4. **Phase 0B is a historical snapshot (SCI-01).** Stated in write-up, notebook, claims register; no clean-rerun claim.
5. **Costs are estimates.** Labelled; operating gap stated; no invoices claimed.
6. **Single submission / unverified official rules.** One-shot gate recorded in the checklist; the owner must save official pages before submission.

## 6. Recommendation

**Ready for owner review; revisions applied.** The write-up is 1,340 words (target range), the notebook correction removes a factual mis-statement, the judge README now delivers value in the first screen, the rubric assessment anticipates the adversarial questions, and the Adoption Toolkit answers “what do I get / what do I own / what does it cost” in one table. Remaining structural weaknesses are disclosed rather than hidden; no measured uplift is claimed anywhere.
