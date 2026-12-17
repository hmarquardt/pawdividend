# Phase 2D decision brief — product acceptance, demonstration and submission readiness

**Status: ready to decide. Nothing pushed, deployed, spent, submitted or published.**

*Full results, gates and completion evidence: `reports/phase-2d-findings.md`. Ordered actions: `reports/phase-2d-owner-checklist.md`.

## 1. Verified competition requirements — and what is still unverified

The official Kaggle pages return only a JavaScript shell to unauthenticated tooling (five URLs tried, identical byte sizes; `petfinder.my/AIFurGood` returns HTTP 403). **No official text could be archived.** Two third-party trackers were retrieved and saved under `research/competition-official/`; they agree on the substance and on these deliverables: ≤1,500-word write-up (one per team), ≤3-minute YouTube video, public restart-and-run Kaggle Notebook, live demo URL kept up during judging, public GitHub repo, and documentation of who pays, how money reaches the rescuer, which steps are simulated, validation, and cost per 1,000 active users. Reported rubric: 30% modelling · 30% effectiveness · 20% function/experience · 10% cost · 10% docs+video. They disagree with the owner's earlier statement on one point: Tavondo says up to 5 submissions a day, the owner said one per team.

**Verified (primary):** nothing. **Owner-confirmed:** simulated payments allowed; one submission per team. **Secondary:** everything in the list above. **Assumed:** winner agreement, eligibility, hosted-URL mandatory. Resolution is two owner actions: save the five pages (`research/competition-official/README.md`), run `scripts/36_verify_competition_archive.py`.

## 2. Product changes (from four-persona journey review)

| # | Finding | Change |
|---|---|---|
| 1 | "Open a sandbox session" showed on every load — `.btn { display:inline-flex }` overrode the `hidden` attribute | `[hidden] { display:none !important }` in `styles.css` |
| 2 | **The AI comparator was invisible in the UI** — judges could not see any model output | After profile creation the panel now shows documented-care signal (83%) **and** the advisory comparator band/estimate with "Research comparison only: it never sets eligibility, priority or funding" |
| 3 | Landing put a settled campaign with RM 0.00 first; "Reversion Consent: YES" jargon | Open pools sort first; plain wording; human campaign status |
| 4 | Intake labels were implementation vocabulary ("Fallback Test", "Minor Units", "Trigger Fallback") | Plain labels; "Shelter & Rescuer Intake" |
| 5 | Operator's first pending item was an unverified org whose Approve button only errored | Disabled button "Blocked: verify organisation first" with a reason |
| 6 | Research tab said "without touching Phase 0B holdouts", scenarios numbered 1,2,3,5 | Rewritten subtitle, scenarios 1–4, sliders explained in words |
| 7 | Donor cards: "No portrait" / "Unspecified" | "No photo — still ranked on documented care" / "Species not recorded" |

No engine, ledger, eligibility, model, API or data change. Screenshots and observations: `artifacts/public/phase2d_journey_review/`; full review: `reports/phase-2d-product-acceptance.md`.

## 3. Hosting recommendation

**Fly.io, one `shared-cpu-1x` 512 MB machine in Singapore, from the repo `Dockerfile` + `fly.toml`; no volume, no database service.** TLS and the certificate for `pawdividend.elasticbanana.com` come from the Fly proxy; `PAWDIVIDEND_SECURE_COOKIES=1` and `PAWDIVIDEND_TRUST_FORWARDED_FOR=1` are already set in the image. **Estimated cost US$3–5/month** (≈ US$8–13 for a 10-week window); teardown is `fly apps destroy pawdividend` plus removing the DNS record. Analytics stays deferred. Full steps, risks and alternatives (Hetzner ≈ €4.30, local-only fallback): `doc/hosting-recommendation.md`. **No expense incurred and no Docker image was built or pushed.**

## 4. Repository and rights

`LICENSE` and `LICENSE-DOCS` now name **Hank Marquardt** as copyright holder with **Elastic Banana** as publisher, all exclusions preserved. Seven confirmations are in `doc/provenance-confirmation-checklist.md` as a tick-box list; the push sequence is `doc/private-push-runbook.md`; `artifacts/public/phase2d_private_push_manifest.json` records `push_authorized: false`. No remote is configured and nothing has been pushed.

## 5. SCI-01 and AI claims

SCI-01 is **resolved by narrowing the claim**, not by new research: the restricted PetFinder.my files are not in the repo, so the isolated rerun cannot be produced. No active document claims strict isolation; the write-up states the limitation; Phase 0B metrics remain labelled historical snapshots. The judge-facing explanation (`research/phase-2d-ai-claims-for-judges.md`) gives metrics, baselines, limitations and the practical contribution in plain language.

## 6. Demonstration and submission artifacts prepared

`reports/phase-2d-demo-plan.md` (hosted plan, judge walkthrough, deterministic scenario data, failure playbook) · `reports/phase-2d-demo-storyboard.md` (2:55 video, shot by shot) · `reports/phase-2d-writeup-draft.md` (1,179 words, required documentation headings, SCI-01 caveat) · `doc/notebook-verification-procedure.md` (restart-and-run, hashes, expected 0.7372 / 0.2050) · `doc/physical-device-acceptance-checklist.md` updated for the **Pixel 9a** and desktop browser · `doc/adoption-toolkit/00-deployment-quickstart.md` added to the toolkit.

## 7. Remaining owner actions

1. Tick the **seven provenance confirmations**, create the private repo, run the push runbook (private only).
2. Save the **five official Kaggle pages**; resolve R1 (one submission vs five a day) and R16 (winner agreement).
3. Approve or decline **≈ US$3–5/month** hosting; if yes, deploy and add DNS.
4. Run the **Pixel 9a + desktop** checklist and sign the outcome.
5. Run the **notebook** restart-and-run; record the **video**; fill the **write-up** placeholders; then make the repo public and submit — each as a separate, explicit approval.

Full ordered list: `reports/phase-2d-owner-checklist.md`.
