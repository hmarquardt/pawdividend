# 04 — Phase 5C owner creative review report

**Date:** 2026-12-18 · **Status: STOPPED AT OWNER CREATIVE REVIEW.** Audio auditions and visual production setup are complete in the isolated workspace `/Users/hmarquardt/pawdividend-video`. **No final narrator or soundtrack has been selected. The complete narration has not been synthesized and the full film has not been rendered.** No publication or competition submission; application production unchanged; application repository private.

Owner-approved parameters honoured: isolated workspace `~/pawdividend-video`; max paid API spend **US$5.00**; no new subscriptions/accounts; Opening A “The Second Look”; target **2:50**; PawDividend visual identity; synthetic narration + fictional imagery disclosures retained.

## 1. Deliverables and exact local paths

| Deliverable | Exact path |
|---|---|
| Revised narration script | `/Users/hmarquardt/aifurgood/reports/phase-5c-production/01-revised-narration.md` · workspace copy `/Users/hmarquardt/pawdividend-video/production/script.md` |
| Revised timed storyboard | `/Users/hmarquardt/aifurgood/reports/phase-5c-production/02-revised-storyboard.md` · workspace copy `/Users/hmarquardt/pawdividend-video/production/storyboard.md` |
| Visual preparation record | `/Users/hmarquardt/aifurgood/reports/phase-5c-production/03-visual-preparation.md` |
| Workspace README / layout | `/Users/hmarquardt/pawdividend-video/README.md` |
| Blind voice audition WAVs | `/Users/hmarquardt/pawdividend-video/out/auditions/voice/voice-candidate-{A,B,C}-{opening,technical,combined}.wav` |
| Voice listening scorecard | `/Users/hmarquardt/pawdividend-video/out/auditions/voice/listening-scorecard.md` |
| Voice answer key + verification | `/Users/hmarquardt/pawdividend-video/out/auditions/voice/ANSWER_KEY.md` · `ANSWER_KEY.json` · `verification-anonymous.json` |
| Blind soundtrack WAVs | `/Users/hmarquardt/pawdividend-video/out/auditions/soundtrack/{music,mix}-track-{A,B,C}.wav` + `narration-reference.wav` |
| Soundtrack scorecard + answer key | `/Users/hmarquardt/pawdividend-video/out/auditions/soundtrack/listening-scorecard.md` · `ANSWER_KEY.md` · `ANSWER_KEY.json` |
| Research chart plates (7) | `/Users/hmarquardt/pawdividend-video/out/stills/chart-*.png` |
| Representative composed stills (7) | `/Users/hmarquardt/pawdividend-video/out/stills/still-*.png` |
| Real live product screenshots (7) | `/Users/hmarquardt/pawdividend-video/out/stills/live/*.png` |
| Manifests + QA | `/Users/hmarquardt/pawdividend-video/out/manifests/{live-stills-manifest,evidence-lock,research-graphics-manifest,representative-stills-manifest,qa-audition-report,asset-manifest}.json` |
| Spend ledger | `/Users/hmarquardt/pawdividend-video/cache/tts/spend-ledger.json` |

## 2. Revised narrative and timed storyboard

Balanced exactly as directed: **0:00–0:18** emotional opening + brand reveal · **0:18–0:58** research findings + negative-result pivot · **0:58–1:19** fundraising mechanism · **1:19–2:32** working product demonstration (**73 s, 43% of the film**) · **2:32–2:50** open-source adoption + closing. **Runtime 2:50; 26 shots; 328 spoken words (~30 s of breathing room).**

- Narration is simplified for a general audience; technical detail lives in graphics (`V-01`…`V-08`) and supporting docs. AUROC/Brier are spoken once at a general level; baselines, per-species caveat and geographic limitation are shown on screen.
- Counterfactual is always qualified: “Under the assumptions we tested, a what-if model found matching only beat a direct grant when unused funds reached the rescuer — **an estimate, not a law**” and on screen: “**ESTIMATED · counterfactual under tested assumptions — not a universal or causal conclusion**.”
- The advisory AI feature is shown live (rescuer preview): documented-care rules signal, advisory comparator line, “Research comparison only: it never sets eligibility, priority or funding”, AUROC 0.7372 / Brier 0.2050 on unseen animals, baselines shown, “Austin, Texas — not a Malaysian probability”, abstention and separation from funding.
- Working-app screen time increased from 32 s to **73 s** (donor 24 s, sponsor 19 s, rescuer + advisory 21 s, operator 9 s), with spills from real live capture only.

## 3. Video production workspace established

Workspace `/Users/hmarquardt/pawdividend-video` created with a dedicated Python 3.12 venv (openai 3.74.0, websockets 17.4, numpy, Pillow, matplotlib); no application code inside it; not published. Proven Dead Reckoning pipeline adapted (unmodified reference copies kept under `reference/dead-reckoning-pipeline/` and `remotion/reference-dead-reckoning-src/`):

| Proven capability | PawDividend implementation |
|---|---|
| Narration synthesis | `scripts/tts_engine.py` (adapted; cached, budget-enforced; `narration.config.json`) |
| Independent transcription & verification | `scripts/narration_verifier.py` (PawDividend glossary + Malaysian names/ringgit/PetFinder.my terms) |
| Voice audition workflow | `scripts/run_voice_auditions.py` + `retry_voice_candidate.py` + `fix_voice_loudness.py` |
| Procedural soundtrack | `scripts/generate_underscore_directions.py` (three directions, original synthesis) + `run_soundtrack_auditions.py` |
| Audio mastering | `scripts/master_audio.py` (adapted; same −14 LUFS / −1.5 dBTP, 2.2:1 ducking, 2400 Hz pocket EQ) |
| Browser capture | `scripts/capture_live_stills.py` (Playwright, live production URL, real UI only) |
| Evidence locking | `scripts/build_evidence_lock.py` → live health/version/seed/notebook lock (14/14 checks passed) |
| Remotion rendering | version set pinned in `package.json`; PawDividend composition authoring is a post-selection task (no film rendered) |
| Final QA | `scripts/qa_audio_auditions.py` (57/57 checks passed) |

## 4. Blind voice auditions (completed)

Three candidates, two identical passages (Opening A, 33 words; technical demonstration, 80 words including Kopi, Harimau, Penang, ringgit, PetFinder.my, PawDividend, Malaysia), plus combined reels. All files anonymised as `voice-candidate-A/B/C-*.wav` and loudness-matched.

**Blinding map (from `ANSWER_KEY.md` — open only after scoring):**

| Blind ID | Provider / model / voice | Opening | Technical | Combined |
|---|---|---:|---:|---:|
| Candidate A | `openai_realtime` / `gpt-realtime-2.1` / **marin** | 11.45 s · WER 0.0000 | 33.00 s · WER 0.0000 | ~45 s |
| Candidate B | `openai` / `gpt-4o-mini-tts-2025-12-15` / **onyx** | 11.20 s · WER 0.0000 | 32.50 s · WER 0.0000 (retry) | ~44 s |
| Candidate C | `openai` / `gpt-4o-mini-tts-2025-12-15` / **cedar** | 11.10 s · WER 0.0000 | 34.05 s · WER 0.0000 | ~45 s |

- **Independent verification:** all 6 samples passed `whisper-1` strict verification at **WER 0.0000** after one targeted retry (Candidate B’s technical sample initially transcribed “PawDividend” as “PetDividend”; the proven spaced brand-name TTS technique fixed it, canonical script unchanged).
- **Malaysian names / ringgit / PetFinder.my:** all checks **1/1 heard** for every candidate (Malaysia, Malaysian, ringgit, Kopi, Harimau, Penang, PetFinder.my, plus PawDividend, Austin, Texas, simulation). Full per-term detail in `ANSWER_KEY.md`.
- **Loudness:** all opening/technical/combined files **−14.00/−14.01 LUFS**; true peaks between −2.62 and −4.34 dBTP.
- **Anonymous files / scorecard:** `listening-scorecard.md` has three blank rows and preference boxes; no provider names appear in WAV filenames.

## 5. Blind soundtrack auditions (completed)

Three original procedural directions at the exact duration of one identical narration reference (`narration-reference.wav`, 33.00 s, anonymised voice audition sample — narrator not selected).

**Blinding map (from `ANSWER_KEY.md` — open only after scoring):**

| Track | Direction | Isolated music LUFS / TP | Mix LUFS / TP | Voice→music post-duck delta | Effective ducking |
|---|---|---:|---:|---:|---:|
| Track A | **Warm Paper** | −22.98 / −12.90 dBTP | −14.00 / −3.92 dBTP | 25.77 dB | 5.77 dB |
| Track B | **Quiet Resolve** | −22.99 / −13.24 dBTP | −14.00 / −3.93 dBTP | 25.66 dB | 5.66 dB |
| Track C | **Ledger of Care** | −22.98 / −12.65 dBTP | −14.00 / −3.91 dBTP | 25.79 dB | 5.79 dB |

- Isolated samples matched within **0.01 LU**; mixes use the same gentle ducking preset and master to **−14.00 LUFS** with ~25.7 dB voice-to-music separation.
- 100% original procedural synthesis (MIT/CC0-style project-authored); no third-party samples, no music purchase, no generic corporate explainer scoring.
- Files: `music-track-{A,B,C}.wav` (isolated) and `mix-track-{A,B,C}.wav` (identical narration + music); scorecard and answer key in the same folder.

## 6. Representative visual frames and evidence discipline

- **7 evidence-backed chart plates** in `out/stills/`: records (`V-01`), H1 adoption difficulty, Pawpularity/failed flags, donor-targeting null, **estimated** reversion counterfactual, **synthetic** allocation, **derived** advisory comparator. Tag verification passed; all four evidence classes (`OBSERVED`, `ESTIMATED`, `SYNTHETIC`, `DERIVED`) are present and visually distinct; counterfactual carries “not a universal or causal conclusion”.
- **7 representative composed stills** (all 1920×1080): opening title, mechanism flow, live donor match preview, live receipt, live advisory comparator, live operator reconciliation, closing end card. Four are composed from **real live screenshots** with typographic overlays only; no mockups.
- **Live capture:** 14/14 checks passed; 7 real screenshots; health `sandbox_simulated_only` / `live_fundraising_enabled: false`; deployed commit `66a73a145aa8…`; manifest saved. Search/recognised text: “Research comparison only: it never sets eligibility, priority or funding.”, “Personal Gift (Donor Receipt Total)”, “Sponsor Matched Separately”, “RECONCILIATION PASS”, MYR + USD.
- **Live observation (no change made):** selecting a bundled portrait returned HTTP 400 (“Select a bundled synthetic portrait.”) on the deployed revision. Capture used the genuine **No photo** path so the documented-care signal (83%) and advisory comparator rendered without fabrication. Recorded for owner decision; application untouched.

## 7. Actual expenditure and remaining budget

- **Tracked estimated spend: US$0.112682** across 14 API calls (`cache/tts/spend-ledger.json`):
  - `gpt-realtime-2.1` / marin — 2 calls — **$0.0647**
  - `gpt-4o-mini-tts-2025-12-15` / onyx — 3 calls (incl. one retry) — **$0.0198**
  - `gpt-4o-mini-tts-2025-12-15` / cedar — 2 calls — **$0.0114**
  - `whisper-1` independent transcription — 7 calls — **$0.0168**
- **Remaining budget: US$4.887318** of the **$5.00** cap.
- No subscriptions, accounts, music purchases or other expenses. **Billing note:** this key does not expose the usage/cost API (as in the prior pipeline); figures are tracked estimates from returned token usage and published rates, not a reconciled invoice. Soundtrack generation and stills cost **$0**.
- No complete narration was synthesized; only the two audition passages per candidate were generated.

## 8. Recommended production selections (recommendation only — owner decides after blind listening)

| Choice | Recommendation | Basis |
|---|---|---|
| Opening | **A “The Second Look”** | Already owner-approved; strong documentary tone |
| Narrator | **Voice Candidate A** (per answer key: `openai_realtime` / `gpt-realtime-2.1` / **marin**) | Both passages WER 0.0000 on first attempt, all names/ringgit/PetFinder.my clean, warm unhurried delivery |
| Soundtrack | **Track A** (per answer key: **Warm Paper**) | Closest to the brief: warm, restrained, not a corporate explainer; matches Phase 5B recommended direction |
| Duration | **2:50** | Inside 2:45–2:55; fallback edits remain from Phase 5B |
| Live capture path | Use the genuine **No photo** path for Harimau on camera and keep the observation recorded (do not change production during freeze) | Live still shows documented-care signal + advisory comparator without fabrication |

## 9. Owner decisions required to begin final production (Phase 5D)

1. **Listen blind first** to `out/auditions/voice/listening-scorecard.md` and `out/auditions/soundtrack/listening-scorecard.md`, then open the answer keys.
2. **Select the narrator:** Candidate A / B / C (or human drop-in).
3. **Select the soundtrack:** Track A / B / C.
4. **Approve the revised narration and 26-shot storyboard** (including the estimated-counterfactual qualification and advisory-AI framing).
5. **Confirm the official duration limit** once the Submission Requirements page is saved (working limit ≤ 3:00; 2:50 target; 90/60/30 s fallbacks ready).
6. **Accept or decide on the live portrait-select observation** (no app change recommended during freeze; use no-photo path on camera).
7. **Authorize Phase 5D final production:** synthesize the complete narration for the selected voice (cached/verified; spend remains far below the $5 cap), record live clips `C-01`…`C-05`, author the Remotion composition, master/render `pawdividend-demo.mp4`, captions/thumbnail, final QA.
8. **Competition requirements remain a separate outstanding gate:** save the official Kaggle pages, resolve R1/R16/R13/R15/R17/R5 and the AI-eligibility question before any submission. No publication or submission in Phase 5D without separate approval.

## 10. Guardrails and verification

- **QA:** `out/manifests/qa-audition-report.json` — **57/57 checks passed** (voice WER/loudness/pronunciation/budget; soundtrack mapping/loudness; chart evidence classes; live checks; stills sizes; evidence lock).
- **Evidence lock:** 14/14 — live simulation-only health, commit `66a73a145aa8…`, Kopi RM 650 remaining, 3 campaigns, 19 needs, MYR pool RM 1,200 / cap RM 100 / consent on, US consent off, notebook AUROC 0.7372 / Brier 0.2050.
- **Application unchanged:** no production code or deployment change; live fundraising safeguards intact (`live_fundraising_enabled: false`); application repository private; workspace separate.
- **Held back deliberately:** no final narrator/soundtrack selection, no complete narration synthesis, no full film render, no publication, no Kaggle submission.

**Phase 5C stops at the owner creative review gate.**
