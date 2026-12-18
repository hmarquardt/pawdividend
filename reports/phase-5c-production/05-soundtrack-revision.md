# 05 — Phase 5C soundtrack revision (owner feedback round)

**Date:** 2026-12-18 · **Status: STOPPED AT THE SOUNDTRACK SELECTION GATE.** The first-round soundtrack candidates were rejected and replaced with three new, hopeful, major-key arrangements. No soundtrack has been selected, no film rendered, no publication/submission, no new paid narration or expense, and production is unchanged.

## 1. Owner feedback applied

- **Voice:** **Onyx (Candidate B) eliminated** (announcer-like delivery). **Marin (Candidate A) is the reference for all new mixes**; Cedar (Candidate C) remains an acceptable backup. No new paid narration was generated.
- **Soundtrack:** all three first-round candidates (Warm Paper, Quiet Resolve, Ledger of Care) rejected as mournful, excessively subdued, funeral-like and buried too deeply.
- **New music direction:** hope, compassion, practical action and second chances. Three distinctly different original arrangements built from scratch with predominantly major-key harmony, uplifting melodic movement and rhythmic variation.
- **Archived rejected round:** `/Users/hmarquardt/pawdividend-video/out/auditions/soundtrack/rejected-round-1/` (audio + manifests). Rejected scripts moved to `reference/phase5c-rejected-soundtrack/` (not active).

## 2. Three new original arrangements

All three are 100% original procedural synthesis (no samples, no third-party audio, no purchases), rendered at **33.00 s** to match the verified Marin technical passage, and loudness-matched as isolated music at **−20 LUFS** (±0.02 LU across the set).

| ID | Name | Key / tempo | Instrumentation | Structure / rhythmic variation |
|---|---|---|---|---|
| **A** | **A Better Tomorrow** | **G major · 100 BPM** | Warm fingerpicked acoustic guitar, light piano, gentle brush percussion | 13 bars: guitar-only intro → piano melody + brushes enter → shaker + soft kick added with 16th guitar pickup → fuller final phrase → ringing G chord. Bright piano motif; gentle brush swishes on beats 2 & 4. |
| **B** | **Small Acts, Big Difference** | **D major · 112 BPM** | Bright melodic mallets, acoustic bass, tasteful percussion | 15 bars: mallets + bass intro → shaker/kick/rim enter → forward 8th mallet comping with melodic top line → **bar-8 break** (bass + sparse mallets only) → full return with 16th shaker infill → final bright D chord ring. |
| **C** | **Second Chances** | **C major · 92 BPM** | Light acoustic folk guitar (strummed), piano, gently building rhythm | 12 bars: gentle guitar strums + piano melody only → 8th strums, acoustic bass and light shaker enter → soft kick + brush, fuller strum pattern, piano melody doubled an octave below → final C chord ring. |

**Brief compliance:** requested tempo ranges matched (A 95–105, B 105–115, C 85–100); major-key language throughout (G, D, C major) with brief relative-minor colour chords only; no drones, no sustained minor-key pads, no funeral/memorial texture, no saccharine ukulele advertising feel, no corporate-explainer scoring.

## 3. Revised mixing — audible music, gentle ducking, gap bloom

- **Reference narration:** `narration-reference-marin.wav` (verified Marin technical passage, 33.00 s; copied from `voice-candidate-A-technical.wav`).
- **Preset:** gentle sidechain ducking **2.0:1** (threshold 0.03, attack 90 ms, release 650 ms), 2400 Hz speech-pocket EQ **−2.0 dB**, music weight 1.0. The former ~24 dB separation rule was **not** reused.
- **Gain tuning:** base gain tuned per track so measured **during-speech separation lands at 14.50 dB** for all three (inside the requested 12–18 dB band), while music blooms in narration gaps.

| Track | Base gain used | Isolated music | Mix | During-speech separation | Gap bloom |
|---|---:|---|---|---:|---:|
| A — A Better Tomorrow | +0.61 dB | −19.99 LUFS / −5.75 dBTP | −14.00 LUFS / −2.51 dBTP | **14.50 dB** | **+4.73 dB** |
| B — Small Acts, Big Difference | −0.73 dB | −19.98 LUFS / −7.30 dBTP | −14.00 LUFS / −2.59 dBTP | **14.50 dB** | **+4.98 dB** |
| C — Second Chances | −0.41 dB | −20.01 LUFS / −5.22 dBTP | −14.00 LUFS / −2.27 dBTP | **14.50 dB** | **+4.33 dB** |

*Separation measured on 25 ms frames (10 ms hop): voice-active frames at −42 dBFS threshold; gap frames below −55 dBFS (percentile fallback); dB difference of mean power. Gap bloom = music level in gaps minus music level during speech. Final mixes mastered to −14.00 LUFS.*

- Music is now an audible creative element under speech (about 14.5 dB below voice) and rises ~4.3–5.0 dB in the sentence pauses; speech remains clearly in front.
- **Owner listening is the final judge** — gains can be nudged ±1–2 dB by ear without changing the arrangements.

## 4. Exact local paths

All under `/Users/hmarquardt/pawdividend-video/out/auditions/soundtrack/`:

| File | Purpose |
|---|---|
| `music-arrangement-A-a-better-tomorrow.wav` | Isolated music — A (33.00 s) |
| `mix-arrangement-A-a-better-tomorrow.wav` | Marin narration + A |
| `music-arrangement-B-small-acts-big-difference.wav` | Isolated music — B |
| `mix-arrangement-B-small-acts-big-difference.wav` | Marin narration + B |
| `music-arrangement-C-second-chances.wav` | Isolated music — C |
| `mix-arrangement-C-second-chances.wav` | Marin narration + C |
| `narration-reference-marin.wav` | Verified Marin technical passage (33.00 s) |
| `SOUNDTRACK_AUDITION_MANIFEST.md` / `.json` | Arrangement descriptions, presets, measurements |
| `listening-scorecard.md` | One-page owner scorecard (blank) |
| `rejected-round-1/` | Archived rejected first-round audio/manifests |

Workspace README: `/Users/hmarquardt/pawdividend-video/README.md`. Scripts: `scripts/arrangement_synth.py`, `scripts/generate_soundtrack_arrangements.py`, `scripts/run_soundtrack_auditions_v2.py`, `scripts/qa_soundtrack_v2.py`.

## 5. Verification and spend

- **QA v2:** `/Users/hmarquardt/pawdividend-video/out/manifests/qa-soundtrack-v2-report.json` — **30/30 checks passed** (tempos vs brief, major keys, 33 s duration, isolated loudness ~−20 LUFS matched, mixes −14 LUFS, during-speech separation 12–18 dB, gap bloom, unchanged ledger, archived rejected round).
- **No new paid narration:** spend ledger unchanged at **US$0.112682** of the **US$5.00** cap; remaining **US$4.887318**. Soundtrack synthesis is local and **$0**; no subscriptions or accounts.
- Existing evidence lock, live stills capture, chart plates and representative stills from the earlier Phase 5C pass remain valid and unchanged.
- Application production unchanged; application repository private (Phase 5C docs only); no film rendered; no publication/submission.

## 6. Owner decision at this gate

- [ ] Listen to `music-arrangement-A/B/C-*.wav` and `mix-arrangement-A/B/C-*.wav` with `narration-reference-marin.wav`.
- [ ] Select **A**, **B** or **C** — or request specific revisions (e.g., tempo, instrumentation balance, melody, mix gain ±dB).
- [ ] Confirm Marin as the production narrator (Cedar acceptable backup; Onyx eliminated).
- [ ] Authorize final production only after selection (complete narration for the chosen voice, live clips, Remotion composition, master/render). No film is rendered before that approval.

**Stopped at the soundtrack selection gate.**
