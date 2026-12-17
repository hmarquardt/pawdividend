# PawDividend Phase 2B remediation findings

**Decision requested at this gate** Independent reverification of the local candidate. Public deployment, competition submission and live operation remain blocked.

The register dispositions cover **32 findings** from the available Phase 2A material. Local verification supports 18 as remediated, 13 as partially remediated, and one as an accepted limitation requiring owner approval. The four independent reports available in the repository were the main audit, deployable model review, public sandbox threat model and competition readiness scorecard. The fifth tracked artifact was the proposed remediation plan. If a separate fifth independent report exists, please supply it for reconciliation before the review closes. [Finding-by-finding register](../doc/audit-remediation-register.md)

## Before and after

| Finding | Before | Local candidate evidence |
|---|---|---|
| SEC-01–03 | Browser contexts saw each other's campaigns. Reset erased shared state. Bootstrap and rescuer writes crossed role and organization boundaries. | Two Chromium processes and three live contexts used separate workspaces. A second-browser reset left the first campaign intact. Anonymous requests, cross-workspace identifiers and unauthorized resets were rejected. |
| SEC-04–05 | Inherited evidence records an arbitrary image reference and raw filesystem error. No API-wide body cap, workspace lifetime or quota existed. | Unregistered images return a bounded error. The workspace has a body cap, timeout, rate limits, table quotas, session cap and TTL cleanup. Public access admission and network capacity still need a release configuration. |
| FIN-01 | Two ISO codes increased one funded amount by 400 minor units while the reconciliation flags read true. | Incompatible money is rejected before posting. Injected currency corruption and equal-and-opposite need errors fail reconciliation. Operator views, statements and exports identify currencies individually. |
| FIN-02–03 | An expired pool matched 100 minor units. The same amount could be matched through a suspended partner, with subsequent reversion grants to the blocked route. | The match window ends exactly at UTC expiry. Early close requires a recorded reason. Suspension blocks new obligations and holds reversion explicitly until review. Reinstatement resumes without duplicate grants. |
| FIN-04–06 | A post-close correction stranded match capacity. Changed retry intent replayed silently. A match-required gift could settle with zero match. Denied grant authority was treated as terminal. | The correction records a simulated sponsor return and linked adjustment. A changed payload conflicts. Match-required checkout enforces a positive match. Pending grant and suspension states can be reviewed again. |
| UX-01–02 | A saved animal could not be selected for its first funding need. Initial checkout was confusing about currency, roles and minor units. | In both desktop and mobile emulation, a fresh intake reached operator approval, sponsor-backed checkout, acknowledgment and reconciliation. A reload preserved the workspace. The mobile viewport showed no horizontal overflow and a 44 px minimum tested button height. |
| SCI-01, ML-01–03 | Competition preprocessing saw held-out category distributions. The historical Austin temporal test mixed in repeat animals and early censoring. Individual intervals and age steps influenced funding. | Fold transforms fit training rows. New Austin comparison distinguishes temporal and unseen cohorts and flags ambiguous outcomes. Runtime allocation uses documented welfare rules and serves no predicted probability or model weights. The restricted competition benchmark has no fresh revalidation score. |
| SCI-02–03, ECO-01 | The narrative treated sparse causal evidence as falsification, compared hybrid under a different budget and implied low operating costs without a validated payer. | Estimates and hypothetical behavior are labeled separately. The reported trial was underpowered for personalization. Shared allocator and multi-seed sensitivity output document scenario trade-offs. Standalone and integrated costs both have a subsidy gap. |
| PUB-01, COMP-01–02 | No root license grant or minimal clear package, and the integration notebook did not fit or evaluate a model. | The local allowlist starts with 20 pinned runtime packages. [Serving manifest](../artifacts/public/phase2b_serving_manifest.json) An output-free Austin notebook completed all six code cells locally. Publication rights, Kaggle execution and eligibility of the simulation-only app remain open. |

Eleven targeted regression cases failed against the preserved Phase 2A audit checkout and pass against the corrected implementation. The full suite passed 46 tests including research integrity, randomized minor-unit amounts, concurrent closure and duplicate refund/reversal, expiry equality, scoped exports and browser journeys. Separate audit evidence covers the baseline model cohort and incomplete notebook. [Inherited baseline evidence](../artifacts/public/phase2b_before_fix_evidence.json) · [Regression suite](../tests/test_phase2b_regressions.py) · [Browser run](../artifacts/public/phase2b_ui_e2e_summary.json)

## Observed local resources and economic scope

The local ASGI run used 16 isolated workspaces and eight concurrent callers. Fixture startup took 32 ms, median session opening 45 ms, median bootstrap 68 ms and median simulated gift 20 ms. Maximum bootstrap was 21,040 bytes, and SQLite files and sidecars including the seed used 3,961,856 bytes. Peak process RSS was 89.5 MB. A separate same-process ledger exercise ran 200 simulated transactions in 0.055 s. These workloads did not exercise a public network, a production base image, a real processor or a real donor.

The Austin run took 11.2 s with peak RSS 647 MB in the research environment. The unseen cohort has zero animals with pre-2021 intake records. The best revised research fit has AUROC 0.7372 and Brier 0.2050 on that cohort. The public candidate uses a different operational rule and carries no individual adoption estimates.

In the expected 1,000-MAU USD scenario, standalone costs are estimated at USD 137.03 per month and integrated costs at USD 84.97. An illustrative USD 18 allowance leaves gaps of USD 119.03 and USD 66.97, respectively. Actual incremental gifts, cost commitments and net revenue remain unobserved. [Resource and sensitivity evidence](../artifacts/public/phase2b_resources_and_economics.json) · [Austin evaluation](phase-2b-deployable-model-evaluation.md) · [Claims and economics](../research/phase-2b-claims-and-economics.md)

## Provisional competition readiness

**50/100 implementation assessment**, up from the independent Phase 2A assessment of 40/100. This is the implementation agent's application of the organizer's weighted categories. It supplies no independent score, acceptance, or eligibility decision.

| Category | Weight | Provisional rating | Points |
|---|---:|---:|---:|
| Data Science and Modeling | 30 | 2/4 | 15.0 |
| Impact and Viability | 30 | 1/4 | 7.5 |
| Functionality and UX | 20 | 3/4 | 15.0 |
| Operating Cost and Margin | 10 | 3/4 | 7.5 |
| Write-up and Video | 10 | 2/4 | 5.0 |

## Remaining publication blockers

- Obtain independent Critical and High finding reverification, the final release-surface review, production-like capacity and security tests on the exact artifact, and release authorization. The candidate is single-process and disposable. Background grant scheduling and asynchronous payment authorization remain outside the verified behavior. Physical-device and assistive technology coverage still needs an owner decision or evidence.
- Obtain owner-confirmed contributor rights, an approved root code and documentation grant, verified third-party notices, model/asset redistribution terms, and the final artifact inventory. The staged specimen is for local review and excludes model weights. No Linux base-image or production runtime audit was performed.
- **Please supply signed-in Kaggle copies of Overview, Evaluation, Timeline, Rules and Data.** Include Submission and award details, eligibility, team deadlines, competition-specific and general rules, winner/IP terms, dataset terms for both original challenges, and any organizer guidance on accepting a simulation-only interactive system. The indexed organizer announcement confirmed public deliverables and dates. Kaggle tab text remained inaccessible. [Competition checklist](../research/competition-compliance-checklist.md)
- The refreshed restricted benchmark needs a genuinely untouched evaluation source before revised performance claims. Malaysian applicability, fundraising impact, and sponsor and charity commitments require separate evidence. Acceptability of the app's tested welfare rules paired with the open-data modeling notebook requires organizer confirmation.

No public link, repository, submission, real funds, official tax receipt or production PetFinder.my request was made in this phase. [Independent reverification plan](phase-2b-reverification-plan.md)
