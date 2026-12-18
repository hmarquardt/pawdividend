# PawDividend

**Open-source, simulation-only sponsor-matched fundraising software for animal welfare organizations**, developed as an Elastic Banana competition entry for PetFinder.my *AI Fur Good*. An organization can deploy, administer and adapt it; Elastic Banana does not operate a fundraising service, acquire donors or process donations.

> **Mandatory safety notice.** `LIVE_FUNDRAISING_ENABLED = False`. Live fundraising, real payments, custody accounts and official tax receipts are disabled by design and by SQLite constraints. `PAWDIVIDEND_LIVE_MODE=1` aborts startup. Complete [doc/live-operation-approval-checklist.md](doc/live-operation-approval-checklist.md) and obtain jurisdiction-specific advice before any real deployment.

- Canonical origin (not yet deployed): https://pawdividend.elasticbanana.com/
- Repository: `hmarquardt/pawdividend` (local tree at `~/aifurgood`)
- Licence: code MIT ([LICENSE](LICENSE)), documentation CC BY 4.0 ([LICENSE-DOCS](LICENSE-DOCS)); excluded items in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## What it does

- **Designated-need gifts.** A donor picks an approved need, a currency and an amount; the gift is restricted to that need and beneficiary route.
- **Capped 1:1 sponsor matching.** A sponsor commits a pool with a per-contribution cap; each gift unlocks a match from the pool, within a UTC window.
- **Consented reversion.** With explicit sponsor consent and operator authorisation, unused pool funds become grants to eligible needs chosen by documented welfare rules plus an organization-rotation penalty.
- **Auditable restricted-fund ledger.** Integer minor units, one currency per organization/need/campaign, beneficiary route snapshots, corrections with original-reference lineage, and reconciliation that re-derives every balance from postings.
- **Simulation-only receipts.** Watermarked acknowledgments that keep the donor's personal gift separate from the sponsor match; official tax receipt flags constrained to zero.
- **Advisory Austin comparator.** A public-domain 30-day adoption-outcome research signal (AUROC 0.7372, Brier 0.2050 on unseen Austin animals) served in pure Python as a clearly labelled comparator. It is not a Malaysian adoption probability and never affects eligibility, funding or ranking.
- **Isolated workspaces.** Each browser session gets a server-issued capability, its own disposable SQLite database, admission limits, rate limits and quotas.

## Quickstart (local)

```bash
uv sync --python 3.12
uv run python scripts/run_pawdividend_app.py      # http://127.0.0.1:8000
uv run pytest -q                                   # test suite
```

Runtime-only (no research stack): `pip install -r requirements-serving.txt`.

## Where things are

| Path | Contents |
|---|---|
| `src/pawdividend/` | Application: `app.py`, `sandbox.py`, `ledger.py`, `reconciliation.py`, `receipts.py`, `charity_admin.py`, `eligibility.py`, `advisory.py`, `intelligence.py`, `privacy.py`, `sustainability.py`, `payment_adapter.py`, `static/` |
| `src/aifurgood/` | Phase 0 research modules (inventory, splits, models, benchmarks) |
| `doc/` | Product definition, ADR-0001/ADR-0002, regulatory compliance, financial invariants, receipts spec, privacy/retention, live-operation checklist, [deployment runbook](doc/deployment.md), [release allowlist](doc/release-allowlist.md), [integration guide](doc/integration-guide.md), [web-standard compliance](doc/web-project-standard-compliance.md), [physical-device checklist](doc/physical-device-acceptance-checklist.md), [contributor provenance](doc/contributor-provenance.md) |
| `research/` | Hypothesis register, datasheets, licence registers, claims register, Austin protocol, competition verification, economics, proposed publishing entry |
| `reports/` | Phase findings, independent audits and reverification, remediation register pointer, scorecards, release recommendation |
| `scripts/` | Reproducible research (`01`–`18`), review harnesses (`19`–`25`), Phase 2C tools (`26`–`33`), Phase 2D readiness tools (`35`–`37`) |
| `artifacts/public/` | Aggregate JSON evidence (no restricted data) |
| `artifacts/private/`, `data/` | Gitignored: restricted data, splits, linkage, ONNX |

## Phase status

- **Phase 0A/0B research** — complete; leakage-audited splits and honest negative results on donor-targeting ML.
- **Phase 1 sandbox, Phase 2B remediation, Phase 2B-R independent reverification** — local candidate accepted for review; every Critical/High financial and isolation finding holds under independent adversarial testing.
- **Phase 2C** — local release engineering: licensing package, SBOM, WPS-01…WPS-28 compliance (`check-build --browser`: 0 errors), hardened headers, admission controls, advisory comparator integration, integration API, economics sensitivity, CI gate.
- **Phase 3 (live demonstration)** — deployed to **https://pawdividend.elasticbanana.com/** on Cloudflare Python Workers (Durable Objects + Static Assets). Closeout: atomic `transactionSync` transactions (12 fault-injection tests), content-based export freshness verification (20/20), live validation 25/25, deployed-revision check (`scripts/44`), completed Adoption Toolkit. Simulation only. See [iteration 1](reports/phase-3-deployment.md) and [closeout](reports/phase-3-closeout.md).
- **Phase 2D** — product acceptance (four personas, targeted UX fixes, advisory comparator now visible in the UI), competition-requirements archive scaffolding, private-push readiness, hosting recommendation (Fly.io, ≈US$3–5/month), demo plan/storyboard, write-up draft, notebook verification procedure, Pixel 9a acceptance checklist.
- **Blocked:** public deployment, competition submission, live fundraising. See [Phase 2C packet](reports/phase-2c-release-approval-packet.md) and [Phase 2D decision brief](reports/phase-2d-decision-brief.md).
- **Phase 5A (competition strategy and submission preparation)** — stopped at the owner review gate: consolidated requirements, rubric review, final write-up, judge README, reproducible notebook, video storyboard, public-release checklist. See [Phase 5A review gate](reports/phase-5a-review-gate.md).
- **Phase 5B (competition readiness and video preproduction)** — private repository synchronized (`0ac41db` pushed; still private), owner-assisted official-page checklist, independent editorial review with revisions, video preproduction package and owner decision report. Stopped at the video production authorization gate. See [Phase 5B owner decision report](reports/phase-5b-owner-decision-report.md).
- **Phase 5C (audio auditions and video production setup)** — isolated workspace `~/pawdividend-video` created and Dead Reckoning pipeline adapted; revised narration/storyboard (2:50, demo 73 s); blind voice auditions (3 candidates, all verified WER 0.0000) and visual preparation (7 evidence-tagged chart plates, 7 representative stills, 7 real live screenshots); tracked spend US$0.1127 of US$5.00. After owner feedback: **Onyx eliminated, Marin used as reference; three new hopeful major-key soundtrack arrangements** (A Better Tomorrow, B Small Acts Big Difference, C Second Chances) mixed to 14.50 dB during-speech separation with gap bloom. **Stopped at the soundtrack selection gate.** See [Phase 5C soundtrack revision](reports/phase-5c-production/05-soundtrack-revision.md) and [first-round owner review report](reports/phase-5c-production/04-owner-creative-review-report.md).
- **Phase 6A (mechanism selection gate)** — video production paused; authoritative PetFinder.my rubric saved; two enhancement candidates evaluated against it: A sponsor campaign planning and B care runway/fundraising target planning. **Recommended: B** (discrete-time competing-risks model: adoption 84 d Brier 0.201 vs 0.256 baseline, AUROC 0.759 vs 0.570; operator target planning). Investigations confirmed the advisory label inversion (strict-xfail regression test added) and root-caused the Worker portrait HTTP 400 (filesystem glob empty in Worker). No production change, no deploy, no paid APIs. **Stopped at the Phase 6A gate.** See [Phase 6A decision report](reports/phase-6a-mechanism-decision-report.md).
- **Phase 6A.1 (multi-shelter validation / model selection gate)** — acquired Sonoma, Long Beach, Louisville and Dallas public shelter datasets (with Austin), harmonized **472,443 episodes**, documented licences/missingness/outcome definitions; comparative validation of Austin-only, pooled, pooled+site, LOSO, site-calibrated and shelter AJ baselines. Chronological **pooled+site** improves adoption 84d Brier **0.1617** vs 0.2159 AJ / 0.2083 Austin-only, AUROC **0.8169** vs 0.6146 / 0.6435, duration MAE **15.9 d** vs 19.6 / 23.4; LOSO discrimination transfers but base-rate calibration fails and simple α site calibration is rejected. No Malaysian/SEA public microdata found; restricted PetFinder archive supports only grouped interval listing model. **Recommended Phase 6B model: pooled multi-shelter competing-risks model** (site-aware variant when local fit history exists). Stopped at model selection gate. See [comparative validation report](reports/phase-6a1-comparative-validation-report.md).
- **Phase 6B (Care Runway Planner implementation / predeployment acceptance gate)** — release candidate trained only on Austin, Long Beach and Louisville (180,371 episodes; public domain / CC BY 4.0 / PDDL); Sonoma and Dallas used as external evaluation domains only (previously examined in 6A.1, explicitly disclosed). Compact pure-Python artifact **336 KB**, parity 2.1 × 10⁻⁸, **2.38 ms/profile**, no paid API. Internal chronological macro: adoption 84 d Brier **0.1735**, AUROC **0.8154**, duration MAE **16.9 d**, target-80 coverage **0.821**, pinball q80 **6.97** vs AJ baseline 0.2316 / 0.5757 / 21.7 d / 9.47; external Sonoma good (0.1225 / 0.863), **Dallas weak (0.361 / 0.626; adoption 4.1% vs 39.6% observed)** — disclosed. Missingness-as-shelter-identifier (rule accuracy 1.0), reduced-feature model and forced-missing robustness evaluated; temporally aligned LOSO re-run (Phase 6A.1 LOSO not portrayed as prospective). Implemented `care_runway` scorer, `POST /api/research/care-runway`, need-form planning panel (planning estimate, conservative scenario, operator override, input-quality warning) and **both defect fixes** (advisory label complement + UI; static portrait allowlist for Workers). No deployment, no live fundraising, no paid services. **Stopped at the Phase 6B predeployment acceptance gate.** See [release-candidate report](reports/phase-6b-release-candidate-report.md) and [acceptance report](reports/phase-6b-predeployment-acceptance.md).

## Key documents

- **Phase 6B (predeployment acceptance gate):** [Release-candidate validation report](reports/phase-6b-release-candidate-report.md) · [Predeployment acceptance report](reports/phase-6b-predeployment-acceptance.md) · [Representative outputs](reports/phase-6b-representative-outputs.md) · [Care runway model card](doc/care-runway-model-card.md) · artifacts: `artifacts/public/phase6b_release_candidate.json`, `phase6b_ablation_and_temporal.json`, `phase6b_planner_examples.json`
- **Phase 6A.1 (model selection gate):** [Comparative validation report](reports/phase-6a1-comparative-validation-report.md) · [Dataset inventory](reports/phase-6a1-dataset-inventory.md) · [Malaysian/SEA assessment](reports/phase-6a1-malaysian-sea-assessment.md) · [Validation artifact](artifacts/public/phase6a1_multi_shelter_validation.json)
- **Phase 6A (mechanism selection gate):** [Decision report](reports/phase-6a-mechanism-decision-report.md) · [Representative outputs](reports/phase-6a-representative-outputs.md) · [Authoritative rubric](research/competition-official/authoritative-rubric-2026-12-18.md)
- **Phase 5C (creative review gate):** [Soundtrack revision](reports/phase-5c-production/05-soundtrack-revision.md) · [First-round owner creative review report](reports/phase-5c-production/04-owner-creative-review-report.md) · [Revised narration](reports/phase-5c-production/01-revised-narration.md) · [Revised storyboard](reports/phase-5c-production/02-revised-storyboard.md) · [Visual preparation](reports/phase-5c-production/03-visual-preparation.md) · workspace: `~/pawdividend-video`
- **Phase 5B (video production authorization gate):** [Owner decision report](reports/phase-5b-owner-decision-report.md) · [Official pages owner checklist](research/phase-5b-official-pages-owner-checklist.md) · [Independent editorial review](reports/phase-5b-editorial-review.md) · [Video preproduction package](reports/phase-5b-video/README.md)
- **Phase 5A (review gate):** [Review gate](reports/phase-5a-review-gate.md) · [Final write-up](reports/phase-5a-final-writeup.md) · [Judge README](reports/phase-5a-judge-readme.md) · [Video storyboard](reports/phase-5a-video-storyboard.md) · [Public-release checklist](reports/phase-5a-public-release-checklist.md) · [Rubric review](reports/phase-5a-rubric-review.md) · [Competition requirements](research/phase-5a-competition-requirements.md) · [Competition notebook](notebooks/phase_5a_competition_notebook.ipynb)
- [Phase 2C findings](reports/phase-2c-findings.md) · [Release approval packet](reports/phase-2c-release-approval-packet.md)
- [Audit remediation register](doc/audit-remediation-register.md) · [Remaining blockers](reports/phase-2br-remaining-blockers.md)
- [Competition verification](research/phase-2c-competition-verification.md) · [Compliance checklist](research/competition-compliance-checklist.md)
- [Adoption toolkit](doc/adoption-toolkit/README.md) — practical guidance for organizations deploying PawDividend, starting with the [deployment quickstart](doc/adoption-toolkit/00-deployment-quickstart.md)
- **Live demonstration:** https://pawdividend.elasticbanana.com/ · [Phase 3 deployment record](reports/phase-3-deployment.md) · [Review guide](reports/phase-3-deployment.md#6-hands-on-product-review-guide-5-minutes) · [Phase 3 closeout](reports/phase-3-closeout.md)
- [Phase 4.1 deployment correction (production interactive restored)](reports/phase-4.1-deployment-correction.md) · [Phase 4 release report](reports/phase-4-release.md) · [Phase 4 redesign (approved rev 2)](reports/phase-4-redesign.md)
- [Phase 2F findings](reports/phase-2f-findings.md) · [Owner checklist](reports/phase-2f-owner-checklist.md) · [Cloudflare release runbook](doc/cloudflare-release-runbook.md)
- [Phase 2E findings](reports/phase-2e-findings.md) · [Cloudflare compatibility spike](doc/cloudflare-compatibility-spike.md) · [Data portability](doc/data-portability.md)
- [Phase 2D findings](reports/phase-2d-findings.md) · [Phase 2D decision brief](reports/phase-2d-decision-brief.md) · [Owner checklist](reports/phase-2d-owner-checklist.md) · [Hosting recommendation](doc/hosting-recommendation.md) · [Provenance checklist](doc/provenance-confirmation-checklist.md) · [Write-up draft](reports/phase-2d-writeup-draft.md)

## Licence boundaries

No PetFinder.my competition data, identifiers, images, text, embeddings or trained weights are present in `src/`, `artifacts/public/`, notebooks or the deployment tree. The optional ImageNet ONNX backbone is excluded. The Austin advisory artifact derives only from public-domain City of Austin data.
