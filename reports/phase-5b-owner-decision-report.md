# Phase 5B owner decision report — competition readiness and video preproduction

**Date:** 2026-12-18 · **Status: STOPPED AT THE PHASE 5B VIDEO PRODUCTION AUTHORIZATION GATE.** Private repository synchronized; editorial revisions applied; video preproduction complete. **No narration generated, no music purchased, no final video rendered, no public repository release, no Kaggle submission, no new expenses, no production code change.**

## 1. Private repository synchronization ✅

| Item | Result |
|---|---|
| Repository visibility | **`hmarquardt/pawdividend` remains PRIVATE** — `gh repo view` → `isPrivate: true`, `visibility: "PRIVATE"` |
| Phase 5A commit pushed | `0ac41db4e94e510a2379a29ca470e8b75f9df4ff` (from `c9c6a4e`) — remote `origin/main` equals local `HEAD` |
| Working tree | clean at the Phase 5A push; Phase 5B artifacts committed locally and pushed to this private remote with the phase (see `git log` for the Phase 5B commit) |
| Repository links | https://github.com/hmarquardt/pawdividend · [Phase 5A commit](https://github.com/hmarquardt/pawdividend/commit/0ac41db4e94e510a2379a29ca470e8b75f9df4ff) (private; accessible to the owner account) |
| Release verifier `scripts/31` | **passed: true** — 52 runtime files, 87 files scanned, 206 leak needles, 0 errors |
| Git history audit `scripts/32` | **passed: true** — 417 tracked/stageable files, 0 findings at sync time (431 after the Phase 5B documents were added; final audit 0 findings) |
| Competition archive `scripts/36` | **ARCHIVE INCOMPLETE** (expected — official pages unsaved) |
| Deployed revision `scripts/44` | **6/6** — deployed `66a73a14` ancestor of HEAD; no runtime file changed since deploy |
| Full test suite | **134 passed in 67.22 s** |
| Visibility change | **None** — not made public |

## 2. Competition requirements — what changed, what is still blocked

**Still blocked on 2026-12-18:** every official Kaggle path returns a 5,963–6,013-byte JavaScript shell (checked `/overview`, `/overview/evaluation`, `/overview/judges`, `/overview/tracks-and-awards`, `/rules`, `/data`, `/overview/submission-requirements`, discussion `765979`); Kaggle API returns **HTTP 401 Unauthenticated**; no `~/.kaggle` credentials exist; `petfinder.my/AIFurGood` returns HTTP 403. **No requirement was resolved from official material; no requirement was invented; third-party trackers remain non-authoritative.**

**Owner-assisted checklist delivered:** [`research/phase-5b-official-pages-owner-checklist.md`](https://github.com/hmarquardt/pawdividend/blob/main/research/phase-5b-official-pages-owner-checklist.md) — direct URLs, exact saved filenames and destination (`research/competition-official/`), per-page text to capture, search terms, a recording template and a step-by-step completion sequence. Key points:

- Required five pages and exact filenames: `official-overview.html`, `official-submission-requirements.html`, `official-data.html`, `official-rules.html`, `official-evaluation.html` (note: the Evaluation URL is `/overview/evaluation`, saved as `official-evaluation.html` so `scripts/36` recognises it).
- Optional pages to save if present: `/overview/judges` → `official-judges.html`; `/overview/tracks-and-awards` → `official-tracks-awards.html`; organizer clarifications in discussions (`765979`, `768679`, `768803`, `768581` — URLs surfaced by public search, not verified) → `official-discussion-<id>.html`; `petfinder.my/AIFurGood` → `owner-announcement.pdf` if reachable.
- **AI-eligibility question (the critical one):** the checklist defines the exact question — *does the competition require AI/ML to directly influence fundraising decisions, or does research-informed advisory AI satisfy eligibility?* — with search terms, four interpretation cases (A: analysis-only requirement → fits; B: meaningful AI in product → arguably fits via advisory comparator; C: AI must decide funding → does **not** match, stop and escalate, no product change under freeze; D: silent → assumption, ask organizer) and a template for recording the official quote.
- **Open assumptions until the pages are saved:** simulated payments permitted (owner-confirmed O1, official sentence required); one submission per team (O2 vs non-authoritative tracker); write-up ≤ 1,500 words; video ≤ 3 minutes; public notebook; live URL; public repo; rubric weights 30/30/20/10/10; deadline 2027-02-28 23:59 UTC; winner obligations compatible with MIT + CC BY 4.0; **advisory AI satisfies eligibility — unresolved**.

## 3. Independent editorial review — recommended revisions (applied)

Full report: [`reports/phase-5b-editorial-review.md`](https://github.com/hmarquardt/pawdividend/blob/main/reports/phase-5b-editorial-review.md). Verdict: credible, unusually honest; strongest asset is the negative-result-to-product chain and the reconciling working demo; weakest points are unmeasured fundraising, non-Malaysian model, unverified AI eligibility and a few Phase 5A statements that needed tightening.

| Artifact | Key revisions applied |
|---|---|
| **Write-up** (`reports/phase-5a-final-writeup.md`, revised in place) | Rewrote the problem for human specificity and restraint; four explicit research findings with evidence tags; clearer **why negative results changed the design**; sharper **where AI provides value**; new equitable-allocation section; demo evidence (38/38, 25/25, 12 fault-injection); practical adoption; cost compute-vs-labour clarity. **New word count: 1,340** (target 1,250–1,350; limit 1,500; was 1,466) |
| **Notebook** (`notebooks/phase_5a_competition_notebook.ipynb`) | **Corrected an inaccurate baseline sentence** (age/species baseline is near chance; the informative comparison is logistic regression 0.6433 → 0.7372 AUROC); added per-species calibration caveat (cat 0.753 predicted vs 0.624 observed); added “Short answers for a skeptical judge” cell. Re-executed: 0 errors, 5 figures, metrics unchanged (0.7372 / 0.2050 unseen; 0.7372 / 0.2042 forward) |
| **Judge README** (`reports/phase-5a-judge-readme.md`) | Added a top “60-second version” line; moved “Why this exists” up; added **What is real / simulated / AI** table; added 134-test evidence and starting-point links; added “what we do not claim”; clarified adoption and operator ownership |
| **Rubric assessment** (`reports/phase-5a-rubric-review.md`) | Added **§7 skeptical judge Q&A** (11 questions with evidence and limits); kept the caveat that rubric weights are secondary and no self-score is claimed |
| **Adoption Toolkit** (`doc/adoption-toolkit/`) | Added **At a glance** table (what you get/supply/costs/does not do/where to start); **four decisions before you start**; **Independent rescuers** section; **Two-week pilot scorecard**; printable rebuilt (HTML 43,540 B; PDF 228,660 B) |

**Residual weaknesses (disclosed, not hidden):** no measured fundraising/adoption/welfare outcome; official AI-eligibility unresolved; Austin model not Malaysian; Phase 0B historical snapshot (SCI-01, no clean rerun claim); operating costs are estimates; single-submission risk.

## 4. Revised narration and storyboard

Preproduction package: [`reports/phase-5b-video/`](https://github.com/hmarquardt/pawdividend/tree/main/reports/phase-5b-video) — short documentary, warm/restrained/technically credible, “Care, not popularity.” identity preserved, original fictional AI-generated imagery with disclosures, no manipulative clichés.

- **Target runtime:** 2:50 (window 2:45–2:55; working limit ≤ 3:00 until the official page confirms it).
- **Narration:** 291 spoken words over six scenes, ~138 s speech, **~32 s of deliberate breathing room** (19% of the film).
- **Two openings:** A “The Second Look” (recommended — 36 words, 0:03–0:21) and B “The Arithmetic of Care” (53 words, thesis-first).
- **Storyboard:** 23 shots with picture, motion, on-screen text, VO cue and disclosure/evidence notes; live demo clips `C-01`–`C-05`; charts `V-01`–`V-09` tied to exact evidence JSON fields; assets `A-01`…`A-10` / `M-01`…`M-16`.
- **Research visualizations:** H1 ablation (QWK 0.4150 / AUROC 0.7746), H2 RMSE 18.1927 vs 20.7307, failed 12 flags 20.7557, H4 null (all Holm p = 1.0, n = 10,017), reversion counterfactual ($1,657 / $1,694 / $1,731 / $1,156), synthetic allocation 97.57% vs 17.66%; every chart carries an `Observed` / `Estimated` / `Synthetic` tag and a scope caveat.
- **Fallback edits:** 90 s, **60 s primary**, 30 s social — each keeps the simulation, AI-image and advisory-comparator disclosures.
- **Voice:** recommended Candidate A `openai_realtime` / `gpt-realtime-2.1` / `marin`; fallback `openai` / `gpt-4o-mini-tts-2025-12-15` / `cedar` (note: retires 6 Jan 2027); human drop-in supported; blind audition protocol and two passages ready.
- **Soundtrack:** three original procedural directions — **1 “Warm Paper”** (recommended), **2 “Quiet Resolve”**, **3 “Ledger of Care”** — zero third-party samples or licences.

## 5. Video production tooling and estimated expenses

- **Proven workflow reviewed:** `/Users/hmarquardt/dead-reckoning-video/video` (Remotion 4.0.286 + React 19 + TypeScript; Playwright capture with cursor overlay; `tts_engine.py`; closed-loop `narration_verifier.py`; procedural `generate_underscore.py`; `master_audio.py` −14 LUFS / −1.5 dBTP; `evidence_lock.py`; `render_video.mjs`; `qa_verify.py`). Detailed reuse map in [`10-workspace-tooling-and-budget.md`](https://github.com/hmarquardt/pawdividend/blob/main/reports/phase-5b-video/10-workspace-tooling-and-budget.md).
- **Workspace recommendation:** create **`/Users/hmarquardt/pawdividend-video`** as an isolated local workspace (production/, scripts/, remotion/, assets/, captures/, cache/, out/, human-voice/; gitignore heavy media). Keep video assets and renders out of the application repository; only preproduction docs remain in `reports/phase-5b-video/`. Not created in Phase 5B.
- **Local tooling observed:** Node v26.13.0, npm 11.20.0, FFmpeg/FFprobe 9.1, Python 3.12.13, Playwright Chromium caches present — no installs made.

| Expense item | Estimate (USD) | Notes |
|---|---:|---|
| Blind voice audition (2 passages × ~3 candidates, TTS + Whisper STT) | ~$0.05–$0.15 | Based on Dead Reckoning pipeline report; verify current pricing |
| Final narration (~2:50, `marin` + `whisper-1` closed-loop verification) | ~$0.25–$0.35 | ~$0.05–$0.10 with `cedar`; $0 if human |
| Original underscore + mastering | **$0** | Procedural synthesis; existing MIT/CC0 scripts |
| Remotion | **$0 direct** | Reuse installed deps; verify Remotion licence terms for the organization before publishing |
| Hosting / storage | **$0** | Existing live demo; local files only |
| **Recommended approval cap** | **$5.00** | No music purchase, no subscriptions, no new accounts |

**Nothing was purchased, generated or rendered in Phase 5B.**

## 6. Specific owner decisions required to begin production (Phase 5C)

| # | Decision | Options | Recommended |
|---|---|---|---|
| **D1** | Create the local video workspace `~/pawdividend-video`? | Approve / decline | **Approve** (isolated; not published) |
| **D2** | Authorize narration/STT spend | Up to **US$5.00** cap / other / none | **Approve US$5.00 cap** |
| **D3** | Opening narration | **A “The Second Look”** / B “The Arithmetic of Care” | **A** |
| **D4** | Voice | A `marin` (`gpt-realtime-2.1`) / B `cedar` (`gpt-4o-mini-tts` — retires 6 Jan 2027) / human | **A (`marin`)** after blind audition |
| **D5** | Soundtrack direction | **1 “Warm Paper”** / 2 “Quiet Resolve” / 3 “Ledger of Care” | **1** |
| **D6** | Duration limit | Confirm from saved official page (assumed ≤ 3:00; fallback edits ready) | Use **2:50**, fallback if shorter |
| **D7** | Confirm claims discipline | No measured fundraising/adoption/welfare claims; advisory AI only; simulation disclosures | **Confirm** |
| **D8** | AI narration disclosure | “Narration is AI-generated.” in YouTube description (if synthetic voice) | **Confirm** |
| **D9** | Optional notebook insert | Include V-08 notebook chart cut-in or keep to live UI only | Keep live UI; V-08 only for social clips |
| **D10** | Competition blocking actions (parallel) | Save official pages; resolve R1/R16/R13/R15/R17/R5; answer AI-eligibility (A/B/C/D) | Complete before submission |

## 7. Guardrails held and gate status

- Production application code, deployment and safeguards untouched; deployed revision `66a73a1` remains the live production code.
- `LIVE_FUNDRAISING_ENABLED = False`; live fundraising, real payments and official receipts remain locked.
- Repository private; no visibility change; no Kaggle submission; no public release; no new paid service or expense.
- Held back intentionally: no paid narration, no music purchase, no final render, no publishing.

**Phase 5B final verification:** pytest **134 passed** (69.19 s); `scripts/31_verify_release_candidate.py` **passed** (52 runtime files, 87 scanned, 206 leak needles, 0 errors); `scripts/32_git_history_audit.py` **passed** (431 tracked/stageable files, 0 findings); `scripts/36_verify_competition_archive.py` **ARCHIVE INCOMPLETE** (expected); `scripts/44_verify_deployed_revision.py` **6/6**; revised notebook re-executed — 0 errors, 5 figures, **0.7372 / 0.2050** unseen and **0.7372 / 0.2042** forward unchanged.

**Phase 5B stops here.** On approval of D1–D8, Phase 5C may begin: create `~/pawdividend-video`, adapt the proven pipeline, run the blind audition within the US$5.00 cap, capture the live demo, master, render and QA — then return for the final release/submission gate.
