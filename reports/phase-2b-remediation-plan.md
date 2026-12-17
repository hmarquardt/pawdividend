# PawDividend Phase 2B remediation plan

**December 17, 2026 · Proposed work from Phase 2A**

This plan records dependencies and acceptance evidence. Phase 2B implementation, publication and live operation require a separate decision. Keep audit inputs and the current frozen competition holdouts intact. Use dedicated synthetic fixtures for regressions and newly defined development and evaluation cohorts for model changes.

## P0 · Public demonstration prerequisites

| Order | Proposed owner | Findings | Work and acceptance evidence |
|---|---|---|---|
| 1 | Application and security maintainers | SEC-01–06, SEC-08 | Choose isolated application instances or server-scoped disposable workspaces. Replace identity-by-persona as the authority boundary. Scope the operator, exports, logs and reset to the workspace, minimize all data contracts and enforce image and API resource bounds. Show two independent judge contexts making simultaneous progress, resetting one, and exporting only their own synthetic data. Document the packaged demo session, cache and request policies. |
| 2 | Ledger and charity domain maintainers | FIN-01–04 | Encode currency in needs, postings and reconciliation, resolve the current administering charity at allocation time and use a controlled clock for UTC expiry. Require a recorded disposition for every cent after close, including after a refund or reversal. Verify one representative donation/close/refund chain with contribution, beneficiary, accounting entries, receipt and sponsor correction linked end-to-end. Include partner suspension between approval and both donation and reversion. |
| 3 | Ledger maintainers | FIN-05–06 | Scope idempotency to authenticated actor and canonical request and make the client reuse a key on retries. Verify positive match at settlement when required. Specify pending and terminal states and category, organization region, currency and capacity restrictions. Add independent regression cases for failed and canceled payments, unresolved sponsor settlement, zero-room gift, mismatched retry, duplicated correction, rollback, and simultaneous writers around the expiry boundary. |
| 4 | Product and frontend maintainers | UX-01–03, ML-01–03 | Connect newly created profiles to need submission, surface money as currency-aware major units, preview gift and match, connect tab and persona transitions, and make read-only and simulated operator actions clear. Stop presenting Austin probabilities and 95% intervals for Malaysian profiles. Acceptance is a complete first-time workflow across physical mobile and desktop with default inputs, keyboard traversal, assistive-technology checks and clear errors for cancellation and mismatch. |
| 5 | Release owner and rightsholders | PUB-01–02, SEC-07, SEC-09 | Create a local allowlisted release candidate with explicit code, docs and asset terms, a third-party notice inventory, scrubbed notebook outputs and optional ONNX omitted. Sign off on release-image and dependency inventory, report outputs, benchmarks and source/asset provenance. Independently review all bundled images, notebooks, package files, history and generated release media. Keep raw data, restricted models, identifiers and working state outside the release package. |

## P1 · Evidence and competition submission

| Workstream | Findings | Acceptance evidence |
|---|---|---|
| Reproducible evidence | SCI-01, ML-01–03, COMP-01 | Freeze per-fold preprocessing and model selection criteria. Reproduce strongest aggregates, disclose historical methodology where necessary, and validate any new modeling on appropriate datasets without repurposing old holdouts as development. Produce a clean public-data-only notebook containing acquisition provenance, baseline, fit, held-out evaluation and error analysis. |
| Policy validation | SCI-02–03 | Compare direct grant, documented-welfare-first and capped match with and without full consented reversion. Reconcile synthetic experiments against the implemented allocation through identical fixtures. Publish sensitivity across seeds, organization-level funding objectives, effective budget, partially funded versus completed needs, and plausible costs and donor response. Report power and uncertainty without claiming equivalence or generalizing historical uplift. |
| Costs and operating responsibility | ECO-01 | Benchmark the intended judge runtime with minimal packages and bounded sessions. Measure time, memory, disk growth, traffic, cold start, backups and restore. Compare a priced standalone operating budget with an explicitly estimated charity-integration budget, including incremental labor, payment costs and confirmed payer. Present all fundraising and sponsor uptake estimates distinctly from realized revenue. |
| Submission package | COMP-01–03 | Check official Kaggle rule text and timing, prepare the public artifact candidate, validate notebook reproduction, test clean installation, and review the actual video and write-up against the five criteria. Resolve public demonstration readiness before requesting approval to supply links. |

## P2 · Future live operation prerequisites

The current simulator remains locked throughout P0 and P1. For any future proposal, the accountable charity would own bank settlement, beneficial use of funds, refund/chargeback policy and official receipting. Require documented jurisdiction-specific review from qualified counsel, accountant and processor, signed funding and partner agreements, risk and privacy acceptance, and an independent review of processor idempotency, real settlement, restricted-fund accounting, statutory reporting and incident response. Satisfy the [live operation approval checklist](../doc/live-operation-approval-checklist.md) and the applicable authorization process before changes involving real funds or participants.

## Independent re-review

- Provide a versioned, diffable candidate and case descriptions with inputs, expected transitions and results. Include all critical and high findings, report corrections, package scope, and unresolved items.
- Have a reviewer outside the implementation and acceptance roles verify the public-ready artifact and signed decision. The public decision covers only the synthetic release reviewed. The live decision remains separate under the documented governance.
- This audit ends at the independent review gate. See the [main findings](phase-2a-independent-audit.md), [scorecard](competition-readiness-scorecard.md), [threat model](public-sandbox-threat-model.md) and [model review](deployable-model-review.md).
