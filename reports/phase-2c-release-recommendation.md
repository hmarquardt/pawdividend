# PawDividend Phase 2C release recommendation

**December 17, 2026 · Independent Phase 2B-R reverification gate.** Prepared by the independent reviewer, who is separate from the Phase 2B implementation and from the Phase 2A audit. This is an engineering and evidence recommendation. It is **not** legal, tax or financial advice, and it does not authorize publication, hosting, submission or live fundraising.

---

## 1. Recommendation

**Do not release the PawDividend candidate to a public hosted demo or to the competition in its current state. Approve one bounded next step: a local-only Phase 2C preparation pass that closes the two Low engineering items and the documentation traceability gaps, and that obtains the owner decisions listed in Section 5.**

The candidate is materially stronger than the Phase 2A baseline and is, in my judgement, ready for local demonstration to the owner and invited reviewers. It is not ready for an unreviewed public link.

| Gate | Recommendation | Reason |
|---|---|---|
| Local review candidate | **Recommend acceptance** | Every Critical and High financial and isolation finding holds under independent adversarial testing; 46 repository tests, 63 independent checks (62 pass, 1 Low), 17 browser checks and an independent research re-run all completed. |
| Public interactive sandbox | **Do not release yet** | SEC-05 admission/TLS/host/container gaps, PUB-01 rights and licence gaps, organizer ruling on a simulation-only demo, UX-03 owner waiver, NEW-01 headers. |
| Competition submission | **Do not submit** | COMP-01 notebook not run on Kaggle; COMP-02/03 no write-up, video or hosted demo; SCI-01 benchmark not revalidated; PUB-01 rights; authoritative rules unread. |
| Live financial operation | **Keep locked** | No live path exists; the entire live approval checklist is unmet; `LIVE_FUNDRAISING_ENABLED = False`, `PAWDIVIDEND_LIVE_MODE=1` refuses startup, tax-receipt flags are constrained to zero. |

The recommendation stops at this gate. No further action in this phase requires, or authorizes, expenditure, repository creation, hosting, submission or live payment capability.

## 2. What the independent evidence supports

1. **Financial integrity.** Currency segregation, UTC expiry enforcement, beneficiary authorization and suspension propagation, post-close disposition, idempotent retry semantics and reconciliation all behave as specified under adversarial mutation and concurrency. Every original Critical and High financial defect was reproducible in the Phase 2A baseline and is not reproducible now.
2. **Isolation and privacy hygiene.** Server-issued capabilities dispatch to per-workspace databases; cross-workspace identifiers fail; reset is scoped, operator-gated, throttled and refused during a write; exports are role-gated and formula-neutralised; errors are generic; images are allowlisted; encryption material is ephemeral; erasure blocks further action.
3. **Honest science.** The deployed engine is documented rules; no probability, interval or Malaysian claim is served; the Austin research reproduces exactly on a re-frozen protocol with disclosed limitations.
4. **Clean proposed artifact content.** Zero restricted identifiers found in 240 sampled needles; zero competition weights or private formats in public paths; zero stored notebook outputs; zero secrets; the staged manifest reproduced bit-for-bit.
5. **Regulatory locks held.** Live adapter, live outcome, tax-receipt toggle and the live-mode environment flag are all rejected; official and deductible receipt flags are constrained to zero in SQLite.

## 3. What the evidence does not support

1. **Any claim of release readiness.** Fourteen findings remain partially remediated and one requires an owner waiver.
2. **Any claim that simulated settlement equals real settlement.** There is no asynchronous authorization, capture, disbursement, chargeback or bank reconciliation path (FIN-06).
3. **Any claim of measured viability.** Donor conversion, sponsor demand, partner cost and care outcomes are unmeasured; every modelled scenario carries a subsidy gap (ECO-01).
4. **Any claim that the app uses machine learning.** It does not, by design; the modeling is a research comparator.
5. **Any claim of eligibility.** Whether a simulation-only demo is acceptable, and whether a rules engine satisfies the modeling expectation, is unresolved and answerable only by the organizer.

## 4. Conditions for the next gate (Phase 2C)

**4.1 Before any public hosted demo.** Close SEC-05 with an admission mechanism, TLS and `secure_cookie=True`, host validation, container memory/CPU limits, a documented single-worker or externalised-session decision, crash cleanup and a load test on the final image at the judging profile. Fix NEW-01. Obtain and record the owner's UX-03 decision. Obtain the organizer ruling on a simulation-only demo. Complete PUB-01: contributor rights, root code and documentation grants, third-party licence texts, portrait provenance, allowlist document and verifier, OS scan and SBOM.

**4.2 Before submission.** Run the Austin notebook restart-and-run-all on Kaggle with attached data provenance (COMP-01); state the notebook-to-app relationship explicitly; produce the write-up and the ≤3-minute video from the hosted build (COMP-02/03); revalidate or defer the restricted competition benchmark (SCI-01); reconcile or remove the eight missing references (NEW-02) and the stale phrase (NEW-04); commit the candidate and archive a diffable baseline (NEW-05); read and comply with the controlling Kaggle Rules, Evaluation, Data, Tracks & Awards and Submission Requirements.

**4.3 Before any live pilot.** Complete the live operation approval checklist in full, including the accountable charity, jurisdiction-specific counsel and accountant, processor contract with provider idempotency and settlement evidence, official receipt templates, sanctions and AML screening, a privacy programme with retention and deletion SLAs, incident response, and signed sponsor and partner agreements. Add the asynchronous payment and disbursement state machine and bank reconciliation described under FIN-06. None of this is authorized by this review.


---

## 5. Decisions the owner must take

| # | Decision | Why it is the owner's, not the reviewer's | Effect of the decision |
|---|---|---|---|
| 1 | **Accept, scope and date the UX-03 waiver, or commission the missing checks.** | Release-acceptance coverage is an owner risk tolerance; the reviewer cannot accept it on the owner's behalf. | Accepting leaves unverified real-device touch/keyboard behaviour, screen-reader announcement quality and first-time-user comprehension, and forbids any WCAG conformance claim. Commissioning one iOS device, one Android device, one screen-reader pass and one naive user removes the limitation. |
| 2 | **Supply the authoritative Kaggle Overview, Data, Evaluation, Judges, Rules, Tracks & Awards and Submission Requirements.** | Only the signed-in owner can read them; the reviewer and the implementation agent both recorded them as inaccessible. | Until they are supplied, eligibility, the rubric text, the winner IP obligations and the requirement for a hosted demo are assumptions. If the rules exclude a simulation-only interactive system, the submission is invalid rather than merely weaker. |
| 3 | **Confirm contributor rights and issue the root code and documentation grants; authorize or replace the portrait artwork.** | Copyright ownership cannot be established by the implementation team. | Without it, PUB-01 stays open and no public repository, notebook or artifact may be published, regardless of technical readiness. |
| 4 | **Accept the subsidy, name a payer, or stop.** | Every modelled scenario is subsidy-negative (USD 57–247/month standalone, USD 31–135/month integrated); only the owner can commit funds or a partner. | Determines whether a public demo can be hosted at all, and whether the viability narrative is honest. |
| 5 | **Authorize (or withhold) the Phase 2C hosting and submission step.** | Expenditure, remote repository creation, public deployment and competition submission are explicitly outside this phase's authority. | Nothing in this review authorizes any of them; the next gate is a separate, explicit decision. |
| 6 | **Keep live fundraising, real payments and official tax receipts disabled.** | The live gate requires charity ownership, counsel and processor agreements that do not exist. | No change is proposed; the locks currently hold and should remain. |

## 6. Scope statement

**Not performed, and not authorized:** any expenditure; any remote Git repository creation or push; any public deployment, domain purchase or hosting; any competition submission or Kaggle upload; any communication with PetFinder.my systems or any live endowment, payment processor or tax authority; any real payment, official receipt or live fundraising capability; any modification of production implementation, repository tests or original datasets.

**Performed:** document review; source inspection; independent adversarial API, concurrency, capacity and tamper testing; independent desktop and mobile browser journeys in headless Chromium; independent re-execution of the Austin revalidation; release staging and hash comparison; restricted-identifier, secret and restricted-weight scanning; two reviewer scripts and two aggregate evidence files added for traceability.

**Reviewer's independence.** I did not implement, remediate or accept any of the findings I assessed. Where my disposition differs from the register (`SEC-06`), the difference is recorded with its reproduction. Where the evidence cannot establish a claim (the eleven pre-fix regression failures, the eligibility of a simulation-only demo, the rubric text), it is recorded as unestablished rather than assumed.

## 7. Sign-off

| Item | Value |
|---|---|
| Gate | Phase 2B-R independent reverification |
| Decision | Local candidate accepted for review; public demo, submission and live operation remain blocked |
| Recommended next step | Local-only Phase 2C preparation against Sections 4.1–4.2, with owner decisions in Section 5 obtained first |
| Automatic expiry of this recommendation | On any material change to the financial, isolation, sandbox, serving-dependency or license surface, or on supply of the authoritative Kaggle rules |
| Evidence | `reports/phase-2br-independent-reverification.md`, `reports/phase-2br-readiness-scorecard.md`, `reports/phase-2br-remaining-blockers.md`, `artifacts/public/phase2br_independent_api_evidence.json`, `artifacts/public/phase2br_independent_browser_evidence.json` |

**Independent score: 45/100** (Phase 2A: 40/100; Phase 2B self-assessment: 50/100). **Release recommendation: not yet — and not without the owner decisions above.**

