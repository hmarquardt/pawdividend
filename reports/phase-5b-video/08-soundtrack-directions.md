# 08 — Three distinct soundtrack creative directions

**Status:** creative directions only — **no music purchased, generated or rendered in Phase 5B.** All three directions are **100% original procedural synthesis** built by adapting the proven MIT/CC0 generator in `~/dead-reckoning-video/video/scripts/generate_underscore.py` (warm pads, felt-piano-like pulse, evolving stereo width, scene-aware dynamic envelope). No third-party samples, no sync licences, no stock music.

**Shared mix targets (from the proven Dead Reckoning master):** integrated loudness **−14.0 LUFS**, true peak ≤ **−1.5 dBTP**, speech pocket EQ around 2400 Hz, gentle sidechain ducking (~2.2:1), voice-to-music level difference ≥ ~24 dB, 48 kHz stereo. Use `master_audio.py` techniques rather than a new mastering chain.

## Direction 1 — **“Warm Paper”** (recommended default)

- **Mood:** quiet morning light; humane, steady, unsentimental. The sound of a small clinic ledger opened on a wooden table, not a charity advert.
- **Key / tempo:** D major / B minor ambiguity; 66–72 bpm; sparse 4-note felt-piano motif repeating with small variations.
- **Texture:** felt-piano motif, warm cello-like pad, low soft sub-pad, airy noise floor; no drums, no string swells, no choir.
- **Scene arc (dB relative to research baseline):** Opening +1.5 → Discovery 0 → Research −1.5 → Solution 0 → Demonstration +0.8 (barely perceptible pulse) → Conclusion +2.2 with a warm resolve and 2 s tail.
- **Why it fits:** supports the emotional opening and the “Care, not popularity.” identity without melodrama; stays out of the way of dense research and UI narration.
- **Implementation:** extend `generate_underscore.py` with a `warm_paper` preset (D-major voicings, 66 bpm pulse, 6-scene gains), keep the synthesized-at-24 kHz → FFmpeg warm filter → 48 kHz path.

## Direction 2 — **“Quiet Resolve”** (most forward-moving)

- **Mood:** a measured walk toward a solution; calm momentum, not urgency. Suits a screening audience that responds to forward motion.
- **Key / tempo:** C major with A-minor verses; 76–84 bpm; soft heartbeat pulse (low tom-like sine, 8th-note breathing) plus soft mallet/pluck motif and warm bass.
- **Texture:** muted plucks, pad bed, gentle pulse; brief lift at the research pivot (“what changed the design”) and a confident but restrained resolution at the end card.
- **Scene arc:** Opening 0 → Discovery +0.6 → Research −0.8 (pulse keeps 4th beat only) → Solution +1.2 → Demonstration +1.8 (soft pulse under UI) → Conclusion +2.6, final C-major add9 resolve.
- **Why it fits:** clearer sense of progression for the research-to-solution movement; still restrained enough for the compassionate opening.
- **Risk:** a pulse can feel like “software demo music”; keep it extremely quiet under speech and absent in the first 10 s.

## Direction 3 — **“Ledger of Care”** (most intimate / minimal)

- **Mood:** almost solo — a single glassy key motif and a low warm drone, leaving room for breath and silence; the most documentarian of the three.
- **Key / tempo:** G major / E minor; 60–68 bpm; a 4-note motif that returns at the close; one soft ticking pulse only during the ledger/consent section (texture, not a clock).
- **Texture:** felt keys, bowed-glass-like pad, low drone, very light transient “paper” clicks; no chord stacks larger than three notes.
- **Scene arc:** Opening −0.5 (very sparse) → Discovery −1.0 → Research −2.0 (almost silent under numbers) → Solution 0 → Demonstration +0.5 → Conclusion +2.0 with the motif resolving to G major.
- **Why it fits:** maximum breathing room and emotional restraint; excellent intelligibility under narration and a strong match for the quiet-documentary direction.
- **Risk:** may feel too spare for a shortlist screening; pair with stronger visual pacing.

## Recommendation and audition path

1. On owner authorization, render three 30–40 s blind test beds (opening + demonstration) using the same cues; loudness-match to −14 LUFS.
2. Owner listens blind with the narration (or a timing reference) and selects one direction; lock it in the workspace `narration.config.json`.
3. Then render the full underscore, duck, master and QA exactly as in the Dead Reckoning pipeline.

**Cost:** **US$0** — procedural synthesis; no purchase or subscription. No music is generated in Phase 5B.
