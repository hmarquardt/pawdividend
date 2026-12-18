# Phase 6E — PawDividend film candidate: production and QA report

**Status: FINAL FILM CANDIDATE READY FOR OWNER REVIEW — STOPPED AT FINAL FILM APPROVAL GATE.** Not published, not uploaded, not submitted; application repository private; application and model unchanged (deployed revision `06cb9ab6`). No application features, training or deployment were touched.

## 1. Creative decisions (settled by owner)

| Decision | Applied |
|---|---|
| Opening | **A — The Second Look** |
| Narrator | **OpenAI Marin** (`gpt-realtime-2.1` via `openai_realtime`); Cedar backup only |
| Soundtrack | **B — Small Acts, Big Difference**, D major, 112 BPM (bright melodic mallets, acoustic bass, tasteful percussion); 100% original procedural synthesis |
| Music balance | Began at **~19 dB** during-speech separation (not the old 24 dB or 14.5 dB); tuned to 19.02 dB frame-based RMS separation with **+7.16 dB gap bloom**, gentle sidechain ducking (2.0:1, threshold 0.03, attack 90 ms, release 650 ms), −2 dB speech-pocket EQ at 2.4 kHz. Mastered narration and mix at −14 LUFS, ≤ −1.5 dBTP. |
| Visual identity | “Care, not popularity.” — photorealistic black-cat hero / Teko title card, editorial typography, ink navy (#101b2e), emerald (#2fba8d/#107a5c), marigold (#e8a334), paper (#f5f2ea) |
| Runtime | **2:55.10** (175.10 s) — within the 3:00 absolute maximum; target 2:50 (see §7 note) |

## 2. Final narrative (reconciled with Phases 6C/6D and the Kaggle execution)

The 12-scene film carries three central ideas: **(1)** animals needing care should not lose funding opportunities simply because they attract less attention; **(2)** PawDividend combines consent-based sponsor matching and responsible allocation with machine learning that helps rescuers plan realistic fundraising targets; **(3)** the science is reproducible, inexpensive and honest about where it works and where it does not.

- **Opening A** — “Some animals wait longer than others… This is about the ones that wait for a second look.” (approved Phase 5C opening retained)
- **Research** — records showed signals; twelve photo-quality flags did not predict; donor targeting never reliably beat a simple match (estimate qualification retained); **Care Runway model trained on 180,371 public shelter records from three US cities**; Dallas did not calibrate — said aloud; “A US planning prior, not Malaysian validation.”
- **Kaggle reproducibility** — narrated and on the evidence plate: retrains on a free Kaggle CPU in about a minute, every checksum verified, every metric reproduced, 336 KB model.
- **Mechanism** — documented need → operator check → capped 1:1 pool → named need → ledger → consent-based reversion.
- **Live product (66.7 s, ≈38% of the film)** — donor (Kopi + RM50 + match preview + receipt), sponsor (direct grant vs capped match; consent ON/OFF), rescuer (Harimau with synthetic portrait), **Care Runway Planner complete**: operator-supplied RM25/day → `14 days × RM 25.00/day = RM 350.00` suggested target → accept → edit; **responsible abstention**: partial inputs → no model target → manual budgeting `30 days × RM 25.00/day = RM 750.00`; operator approval + reconciliation PASS.
- **Closing** — simulation built to be adopted; MIT code, CC BY 4.0 documentation, operator toolkit; “look twice. Care, not popularity.”

Technical measures (AUROC 0.8154 vs 0.5757; Brier 0.1735 vs 0.2316; duration error 16.9 vs 21.7 days; Dallas 4.1% predicted vs 39.6% observed; Kaggle 60.1 s / 16 of 16 checksums / 0.0 discrepancy / 2.67e-08 parity / 336 KB / 8 figures 0 errors) are carried by charts and evidence captions, not dense narration. All claims match the verified artifacts (`film-evidence-lock.json`, 11/11 checks). No Malaysian predictive validation, measured donation uplift, improved adoption or guaranteed care funding is claimed.

## 3. Deliverables and exact local paths

| Deliverable | Path |
|---|---|
| **Full-resolution MP4 candidate** (1920×1080, 30 fps, H.264 High/yuv420p/bt709, AAC 192k 48 kHz stereo, English captions embedded, +faststart) | `~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` (81.34 MB, 175.133 s) |
| Caption file (SRT, 46 cues, 369 words; also burned in and embedded) | `~/pawdividend-video/out/captions.srt` |
| Final narration script | `~/pawdividend-video/production/final-script.md` |
| Timed storyboard | `~/pawdividend-video/production/final-storyboard.md` |
| Final audio mix (`−14.00 LUFS`, `−1.50 dBTP`, LRA 3.1; narration stem also `−14.00 LUFS`) | `~/pawdividend-video/cache/master-mix.wav` · narration `~/pawdividend-video/out/narration.wav` |
| Representative frame contact sheet (12 scenes) | `~/pawdividend-video/out/pawdividend-contact-sheet.png` (JPEG copy in app repo reports) |
| QA report | `~/pawdividend-video/out/manifests/film-qa-report.json` (29/29 checks) |
| Expenditure report | `~/aifurgood/reports/phase-6e-video/expenditure-report.md` |
| Evidence lock | `~/pawdividend-video/out/manifests/film-evidence-lock.json` (11/11 checks) |
| Production evidence copies (repo) | `reports/phase-6e-video/` |

## 4. Production pipeline executed

1. **Narrative** reconciled into `scenes.json` (12 scenes, 380 narration words).
2. **Narration synthesis** with Marin via `scripts/tts_engine.py --render`; every scene independently transcribed by `whisper-1`; strict zero-error verification. Retries under strict verification: scene-03 (spelling), scene-04 (US→u s), scene-06 (need→mead), scene-09 (number words), scene-12 (CC BY/plain). Wording adjusted to remove ambiguous spellings; final accepted scenes: **12/12 at WER 0.0000**, tagline verified. Total speech 162.00 s; timeline 175.10 s.
3. **Live capture** (`scripts/capture_film_clips.py`): deployed revision `06cb9ab6c484a8d4030ed6ca9aebc3491c77f227` verified live; five fresh 1920×1080 browser recordings against https://pawdividend.elasticbanana.com (donor, sponsor, Care Runway complete, abstention/manual budgeting, operator). **32/32 capture checks passed, 0 page errors, 0 mockups**; clips trimmed to the real UI start (~4.3 s). 13 stills captured.
4. **Charts** (`scripts/make_phase6_graphics.py`): three new OBSERVED plates (Care Runway validation; external limits/Dallas; Kaggle execution) in the established chart style, generated from verified aggregates.
5. **Soundtrack** (`generate_soundtrack_arrangements.py --only B --duration 175.1`): Small Acts, Big Difference, D major, 112 BPM, 175.10 s, −20.00 LUFS / −7.35 dBTP; 100% original. Mix preset tuned from the owner's ~19 dB starting point: base gain +2.40 dB → **19.02 dB** during-speech separation; gap bloom **+7.16 dB**; gentle ducking.
6. **Mastering** (`master_audio.py --underscore cache/music-arrangement-B-small-acts-big-difference.wav --mix-preset mix_b_small_acts_19db`): narration −14.00 LUFS / −1.50 dBTP; mix −13.99 LUFS / −1.50 dBTP / LRA 3.1; voice-to-music loudness delta 9.09 dB; 46 caption cues written.
7. **Remotion render** (`scripts/render_film.mjs`, Remotion 4.0.286, 5,254 frames, H.264 crf 18): brand composition `PawDividendFilm` with image-sequence plates, genuine OffthreadVideo clips, lower thirds, callouts, AI-image labels, burned-in captions, caption bottom offsets per scene type. FFmpeg muxed master mix + `mov_text` subtitle track; `-shortest` was removed after it stalled at the subtitle end — the final duration is set by the complete 5,254-frame video (175.133 s), with the 175.10 s audio ending naturally.
8. **QA** (`scripts/qa_film.py`): **29/29 checks passed**; exported early/mid frames for all 12 scenes and built the 4×3 contact sheet.

## 5. QA results (29/29)

- Container: H.264 High, 1920×1080, 30 fps, yuv420p, bt709 tags; AAC 48 kHz stereo, 182 kbps; English `mov_text` captions embedded; `+faststart`. Duration 175.133 s; 81.34 MB.
- Loudness: integrated **−14.0 LUFS**, true peak **−1.44 dBTP**, LRA 3.1; peak sample 0.8575; **0 clipped samples**; longest silence 2.1 s.
- Captions: 46 cues, monotonic, inside the film (first 1.0 s → last 173.3 s), caption text covers the narration (369/369 words).
- Narration: 12/12 scenes verified at WER 0.0000 with the closing tagline verified; Marin / `gpt-realtime-2.1`.
- Scenes: contiguous timings (end 175.10 s), frame sum 5,254; all 12 chart/share stills present.
- Live capture: 32/32 checks, revision `06cb9ab6`, zero page errors; genuine production UI only.
- Evidence consistency: internal AUROC 0.8154 vs 0.5757; duration 16.89 vs 21.75 d; Dallas 4.1% predicted vs 39.6% observed; Kaggle COMPLETE, 60.1 s, all checks, 0.0 metric discrepancy; new OBSERVED chart plates verified.
- Required disclosures present: AI-generated images of fictional animals; fictional animals and AI-generated narration; simulation only — no real payments or official tax receipts; operator-controlled, editable targets; US planning estimate — not a Malaysian prediction.

## 6. Expenditure

Cumulative tracked spend **US$0.727100** of the **US$5.00** ceiling (prior $0.112682 + Phase 6E **$0.614418**: Marin $0.576268 including strict-verification retries, whisper verification $0.038150). Remaining **US$4.272900**. No purchases, subscriptions, accounts or paid compute; soundtrack original; Kaggle free CPU. Details: `reports/phase-6e-video/expenditure-report.md`.

## 7. Honest notes and residual limitations

- **Runtime is 2:55.10**, five seconds over the 2:50 target but within the authorised 3:00 maximum. The extra length comes from the Care Runway Planner demonstration and reproducibility evidence; retiming to exactly 2:50 would require cutting narration/breathing room (owner can request a trim).
- **Listening verification:** the mix was tuned numerically to the owner's ~19 dB starting point (measured 19.02 dB during-speech separation, 7.16 dB gap bloom, 9.09 dB loudness delta, −14 LUFS / −1.5 dBTP). Automated checks cannot replace a human listening test; confirmation by ear is recommended at approval.
- **Not attached:** PetFinder.my competition data was not used in the live capture or reproduction; the film refers to previously computed aggregate evidence and the published Care Runway/Kaggle evidence only.
- **No causal or local validation claims:** US planning prior; no Malaysian validation; no measured uplift; simulated UI and fictional data throughout.
- **Still no publication:** no upload, no Kaggle submission, no public repository/dataset changes, no redeployment.

## 8. Owner review checklist (final film approval gate)

1. Watch `~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` (captions burn-in by default; embedded track optional).
2. Listen to `~/pawdividend-video/cache/master-mix.wav` and compare the music level (~19 dB) by ear; request a mixer adjustment if desired.
3. Open `~/pawdividend-video/out/pawdividend-contact-sheet.png` and the final script/storyboard in `reports/phase-6e-video/`.
4. Decide: **approve as final** or **request edits** (trim to 2:50, mix level, narration phrasing, shot debugging).
5. Public release/upload remains a separate, owner-only action after approval.
