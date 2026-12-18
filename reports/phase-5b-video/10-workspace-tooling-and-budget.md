# 10 — Workspace, tooling reuse and estimated expenses

## 1. Recommendation: a separate local workspace at `~/pawdividend-video`

**Recommendation:** create a separate local video production workspace at **`/Users/hmarquardt/pawdividend-video`** on owner authorization. Keep video assets, captures, TTS caches, underscore renders, Remotion output and audition files **out of `/Users/hmarquardt/aifurgood`**. Only the preproduction documents (`reports/phase-5b-video/`) and links to repository evidence belong in the application repository. This mirrors the proven Dead Reckoning separation (`~/dead-reckoning-video/video` while the app lived elsewhere).

### Proposed layout

```
~/pawdividend-video/
  README.md                  # what this is, consent/disclosure rules, commands
  production/
    script.md                # copy of 02-narration-script.md
    storyboard.md            # copy of 03-shot-storyboard.md
    scenes.json              # 6 scenes, timings, narration, lower-thirds, callouts
    narration.config.json    # provider/voice, soundtrack preset, verification settings, budget cap
    evidence-lock.json       # frozen facts: health, version commit, seed values, notebook metrics
    capture-manifest.json    # per-clip provenance + hashes
  scripts/                   # adapted, de-branded copies of the proven pipeline
  remotion/                  # adapted PawDividend composition (6 scenes, brand palette)
  assets/                    # copies of repo portraits/hero/social-card at build time
  captures/                  # raw 1920x1080 clips (gitignored)
  cache/                     # tts/, underscore.wav, master-mix.wav, remotion-public/ (gitignored)
  out/                       # pawdividend-demo.mp4, captions.srt, youtube-thumbnail.png, qa-frames/ (gitignored)
  human-voice/               # optional scene-01.wav … scene-06.wav drop-in
  .gitignore                 # ignores captures/, cache/, out/, *.wav, *.mp4, node_modules
```

- **Do not** make `~/pawdividend-video` a public repository or push it anywhere. It can be a local folder (or a separate private repo later if the owner wants history). Nothing from it enters the public application repository except final links and the preproduction docs already here.
- **Copy, don't symlink, the portraits at capture time** — record the SHA-256 and AI-generation label in the workspace manifest.

## 2. Proven Dead Reckoning workflow to reuse

Source workspace (read-only reference): `/Users/hmarquardt/dead-reckoning-video/video/`. Reuse the techniques and adapt these scripts; do **not** copy Dead Reckoning product content, CoinGecko/Solana names, hard-coded URLs, tags, prompts or credentials.

| Dead Reckoning script | PawDividend adaptation |
|---|---|
| `scripts/tts_engine.py` | Same provider adapters (`openai_realtime`, `openai`, `gemini_tts`, `macos`, `human`); new `narration.config.json` with 6 PawDividend scenes, the recommended voice, budget cap and verification rules |
| `scripts/narration_verifier.py` | Same closed-loop `whisper-1` comparison and retry policy; add PawDividend critical terms (“PawDividend”, “PetFinder.my”, “ringgit”, “Kopi”, “one-to-one”, “simulation”) and the closing line “Care, not popularity.” |
| `scripts/generate_underscore.py` | Replace D-Dorian 7-scene envelope with a 6-scene PawDividend preset (Direction 1 `Warm Paper` recommended; see `08-soundtrack-directions.md`); still 100% original synthesis (MIT/CC0) |
| `scripts/master_audio.py` | Same 48 kHz stereo, −14 LUFS / −1.5 dBTP mastering, ducking, captions and `scene-manifest.json`; adjust paths and scene IDs |
| `scripts/audition_soundtrack_mixes.py` / `bakeoff_v2.py` | Optional blind voice/mix auditions; keep the same randomisation and loudness-matching protocol |
| `scripts/capture_site.py` | Adapt base URL to `https://pawdividend.elasticbanana.com`; implement clips `C-01`…`C-05` from `05-browser-capture-checklist.md`; keep the injected cursor overlay; rewrite manifest fields |
| `scripts/evidence_lock.py` | Build a PawDividend evidence lock: `/api/health` (simulated only), `/version.json` commit, seed expectations (Kopi RM650 remaining; 3 campaigns; 19 needs), notebook metrics (0.7372 / 0.2050), no restricted strings; **fail closed** if live data contradicts narration |
| `scripts/render_video.mjs` + `remotion/src/{index,Root,DemoVideo,Thumbnail}.tsx` | Adapt to 6 scenes and PawDividend palette/fonts; output `pawdividend-demo.mp4` (1920×1080, 30 fps, H.264/AAC) and `youtube-thumbnail.png` (1280×720); keep the local Playwright-Chromium lookup |
| `scripts/qa_verify.py` | Adapt paths; verify 1920×1080/30 fps/H.264/AAC, duration 2:45–2:55 (or confirmed limit), −14 LUFS / ≤ −1.5 dBTP, per-scene QA frames, captions, secret scan |
| `scripts/test_narration_verifier.py` | Adapt tests to the PawDividend canonical script and critical terms |
| `AUDIO_PRODUCTION.md`, `RIGHTS_AND_GOVERNANCE.md`, `DEC13_REFRESH_RUNBOOK.md` | Replace with PawDividend equivalents: voice/mix decisions, asset governance (AI imagery, original underscore, AI-voice disclosure), evidence-refresh runbook |

**Local tooling already observed available (no installs yet):** Node `v26.13.0`, npm `11.20.0`, FFmpeg/FFprobe `9.1`, project Python `3.12.13`, Playwright Chromium caches present. Node 22+ is the Remotion requirement; the observed Node 26 satisfies it — verify Remotion compatibility in a dry run on authorization. Remotion 4.x, React 19 and TypeScript were used in the Dead Reckoning workspace; reuse that pinned `package.json` version set.

## 3. What will happen after Phase 5C authorization (no production yet)

1. Create `~/pawdividend-video`; copy the preproduction docs; create the layout above.
2. Adapt the scripts with PawDividend URLs, scene IDs and brand palette; remove all Dead Reckoning references.
3. Copy the AI-generated portraits/hero from the repo into `assets/` with SHA-256 recorded.
4. Build the evidence lock; build the three soundtrack test beds; run the blind voice audition (budget cap US$5.00).
5. Owner selects voice, opening (A/B) and soundtrack direction.
6. Capture live footage with the checklist; build motion plates; run TTS + verification (`whisper-1`), underscore, master, Remotion render, QA.
7. Owner reviews `out/pawdividend-demo.mp4`; captions and thumbnail; upload Unlisted; record the link for the owner checklist.

## 4. Estimated expenses (no spend without explicit approval)

| Item | Estimate (USD) | Notes |
|---|---:|---|
| Voice audition (2 passages × 3 candidates, TTS + Whisper) | ~$0.05–$0.15 | Same pricing basis as Dead Reckoning; verify current pricing |
| Final narration (~2:50, `marin` + Whisper verification) | ~$0.25–$0.35 | Or ~$0.05–$0.10 with `cedar`; free if human |
| Original underscore + mastering | **$0** | Procedural synthesis, existing MIT/CC0 scripts |
| Remotion | **$0** direct | Reuse installed dependencies; check Remotion licence terms for your organization before publishing (same check as the Dead Reckoning workspace) |
| Hosting / storage | **$0** | Existing live demo; local files only |
| **Recommended approval cap** | **$5.00** | Caps narration/STT; no music purchase; no new accounts or subscriptions |

**Explicitly not in scope / not done in Phase 5B:** no narration generated, no music purchased or generated, no video rendered, nothing published, no new paid service, no account created, no application code change.

## 5. Recommended owner approval scope for Phase 5C

- Approve `~/pawdividend-video` as a local workspace (not published).
- Approve the **US$5.00** narration/STT cap (and only that).
- Choose: opening **A** or **B**; voice candidate **A (`marin`)** / **B (`cedar`)** / human; soundtrack direction **1 / 2 / 3** (recommended: A, A, 1).
- Confirm the official duration limit (when the official page is saved) and whether the video must be ≤ 3 min, ≤ 60 s, or other.
- Confirm the AI-voice/narration disclosure wording for the YouTube description (recommended: “Narration is AI-generated.” if a synthetic voice is used).
