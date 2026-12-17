# PawDividend Phase 2B-R readiness scorecard

**December 17, 2026 · Independent Phase 2B-R assessment.** Rubric weights are taken from the organizer announcement as transcribed in [the competition compliance checklist](../research/competition-compliance-checklist.md): video screening followed by 0–4 ratings in Modeling (30%), Impact and Viability (30%), Functionality and UX (20%), Operating Cost and Margin (10%), Write-up and Video (10%). The controlling Kaggle **Evaluation**, **Judges** and **Rules** text could not be read by this reviewer, so weights, rating definitions and eligibility rules are inherited, not independently confirmed.

**Independent score: 45 / 100.** Phase 2A independent score: 40 / 100. Phase 2B implementation self-assessment: 50 / 100.

## 1. Rubric

| Category | Weight | Rating | Points | Independent evidence | Principal gap |
|---|---:|---:|---:|---|---|
| Data Science and Modeling | 30 | 2/4 | 15.0 | Leakage-audited grouped holdouts and ablations; re-frozen Austin protocol with competing-risks-aware labels, cluster bootstrap, reliability bins and label bounds; independently re-run and reproduced exactly (AUROC 0.7372 / Brier 0.2050 unseen); underpowered causal trial reported with SE and Holm p; deployed engine is documented rules with no fitted parameters and no invented probabilities. | No learned model in production; AUROC ≈ 0.74 on a US municipal cohort; no Malaysian validation; restricted benchmark has no fresh cohort; notebook-to-app linkage unconfirmed; a judge may read the rules engine as "not the ML". |
| Impact and Viability | 30 | 1/4 | 7.5 | Coherent mechanism (designated need, capped 1:1 match, explicit consent, consented reversion, operator review); clear software-provider vs charity-operator separation; regulatory analysis with cited authorities and an explicit "not legal advice" boundary. | No measured donor conversion, sponsor demand, partner marginal cost or care outcome; every modelled scenario needs a subsidy; no confirmed payer, charity partner or counsel sign-off; Malaysian applicability unvalidated; winner obligations unknown. |
| Functionality and UX | 20 | 3/4 | 15.0 | Independently driven on desktop and mobile: isolated disposable workspaces, full four-role journey, currency-major checkout with match preview, separated receipts, `PASS` reconciliation, reasoned early close, scoped CSV/JSON export; reset isolated, throttled and refused in flight; rate, quota and capacity bounds verified. | No authorized hosted URL; single-process in-memory session registry; no admission control; physical-device and screen-reader coverage open (UX-03); persona switching inside one workspace is a deliberate simplification a judge may not expect. |
| Operating Cost and Margin | 10 | 2/4 | 5.0 | Transparent standalone vs charity-integrated budgets with explicit gaps and break-even framing; local measurements reproduced within noise (cold 44.8 ms, bootstrap 54.4 ms, gift 20.4 ms, 21 KB bootstrap, ~84 MB RSS, ~3.96 MB for 16 workspaces). | No vendor quote, no container image, no measured public traffic, no payer; every scenario subsidy-negative; no SBOM or OS scan. |
| Write-up and Video | 10 | 1/4 | 2.5 | Storyboard matches verified behaviour; claims register separates observed, derived, estimated, synthetic and hypothetical. | No write-up, no recorded video, no public notebook URL, no public repository, no root licence grant. |
| **Total** | **100** | | **45.0** | | |

## 2. Why this differs from 50/100

One category, one point: **Operating Cost and Margin 2/4 instead of 3/4**. The cost model is honest and well labelled, but the category is *cost and margin*, and in the expected 1,000-MAU case the standalone gap is USD 119.03/month and the integrated gap USD 66.97/month against an illustrative USD 18 allowance, with no quote, no measured traffic and no payer. A 3/4 would imply a credible path to a funded operating case; the evidence establishes a credible *estimate of the shortfall*, which is a 2. Modeling was not raised to 3/4 despite the research quality, because the judged artifact is the fundraising system, whose runtime makes no modeling claim, and the competition-specific benchmark remains unrevalidated.

## 3. Sensitivity

| Scenario | Score | Driver |
|---|---:|---|
| Demo never hosted and no write-up/video submitted | 40 | Functionality 2/4, Write-up 1/4 |
| Current evidence, demo authorized and hosted, write-up and video submitted | 50–52 | Functionality 3/4 plus Write-up 2/4 |
| Organizer confirms a rules-based engine plus open-data notebook is acceptable | +0 to +5 | Modeling 2→3 at the reviewer's discretion |
| Measured pilot: sponsor demand, donor conversion and a funded operating gap | +7.5 to +15 | Impact 1→3 |

No scenario available on current evidence exceeds 52 without new empirical data, because Impact and Viability carry 30% and are unevidenced.

## 4. Readiness by gate (separate from the rubric)

| Gate | Status | Blocking conditions |
|---|---|---|
| **Local review candidate** | **Ready for local review** | None outstanding on money, identity or isolation. NEW-01 (headers) is Low and local-only. |
| **Public interactive sandbox** | **Blocked** | SEC-05 (admission control, network rate limits, TLS/Secure cookie, host validation, container limits, crash cleanup, single-worker session registry), SEC-09/PUB-01/PUB-02 (root licence grant, contributor rights, third-party licence texts, SBOM/OS scan, final artifact inventory), COMP-02 (organizer acceptance of a simulation-only demo), UX-03 owner waiver, NEW-01. |
| **Competition submission** | **Blocked** | COMP-01 (Kaggle restart-and-run, notebook-to-app linkage), COMP-02/COMP-03 (write-up, 3-minute video, public links), PUB-01 (publication rights), SCI-01 (no fresh untouched restricted-benchmark cohort), and the unreadable authoritative Kaggle sections. |
| **Live financial operation** | **Locked** | The entire [live operation approval checklist](../doc/live-operation-approval-checklist.md): accountable charity, jurisdiction-specific counsel and accountant, processor contract with idempotency and settlement proofs, official receipt templates, AML/sanctions, privacy programme, incident response, sponsor agreements. No asynchronous authorization, capture, disbursement, chargeback or bank-reconciliation path exists. |

## 5. Confidence and uncertainty in this score

- **High confidence** in the engineering and honesty of the candidate: I re-ran the suite, built independent adversarial scenarios, drove two browsers and reproduced the research numbers.
- **Moderate confidence** in the rubric weights and rating scale: they come from the organizer announcement as transcribed locally and are corroborated only in part by a third-party tracker (dates, prize, team size, submissions per day, judging by PetFinder.my and Kaggle reviewers).
- **Low confidence** in eligibility: whether a simulation-only hosted demo, a rules-based engine and an Austin notebook satisfy the official rules is unresolved. If the answer is no, the submission is not merely lower-scoring but **invalid**, which no amount of local remediation can fix.
- **Known blind spots:** no physical device, no screen reader, no first-time user, no hosted deployment, no container build, no multi-worker run, no live payment processor.

[Full reverification report](phase-2br-independent-reverification.md) · [Remaining blockers](phase-2br-remaining-blockers.md) · [Release recommendation](phase-2c-release-recommendation.md)

