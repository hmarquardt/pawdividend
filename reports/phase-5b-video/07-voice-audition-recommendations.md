# 07 — Voice audition recommendations

**Status:** recommendations only — **no narration generated and no paid call made in Phase 5B.** Reuse the proven Dead Reckoning workflow (`~/dead-reckoning-video/video/scripts/tts_engine.py`, `narration_verifier.py`, `bakeoff_v2.py`, `NARRATION_BAKEOFF_V2.md`) rather than building a new voice stack.

## 1. The voice we are looking for

- **Register:** warm, calm, mid-low; a documentary narrator, not an announcer. Think “telling one person a true story”, not “launch video”.
- **Pace:** ~120–135 words per minute with natural breath; comfortable pausing at `//` and `[pause]` in `02-narration-script.md`.
- **Tone:** compassionate but restrained; no sing-song, no urgency, no salesmanship, no exaggerated sympathy.
- **Articulation priorities:** “PawDividend”, “PetFinder.my” (dot-my clear), “Malaysia”, “ringgit”, “Kopi”, “one-to-one”, “CC BY”, “simulation”.
- **Consistency:** identical voice and pace across all six scenes; the film has long quiet passages, so sibilance and breath noise matter.

## 2. Candidate shortlist (same provider menu as the proven pipeline)

| Order | Candidate | Why | Watch-outs |
|---|---|---|---|
| **A (recommended first audition)** | `openai_realtime` · `gpt-realtime-2.1` · voice **`marin`** | Warm, unhurried documentary tone; was the Dead Reckoning owner-approved narrator; earlier tests showed natural breath and pacing | Stochastic WebSocket output; closed-loop `whisper-1` verification required; watch “ringgit” / “Kopi” slips |
| **B (clean studio fallback)** | `openai` · `gpt-4o-mini-tts-2025-12-15` · voice **`cedar`** | Clean studio finish; inexpensive; proven fallback; strongest verbatim result in the prior bake-off | Per the Dead Reckoning config, this pinned snapshot **retires 6 Jan 2027** — if the recording slips past that date, re-audition against a supported model |
| **C (human drop-in)** | Human narrator, scene WAVs in `human-voice/` | The most human and most controllable; no synthetic-voice disclosure needed | Requires scheduling and a quiet room; no cost is budgeted; optional |
| **D (optional, only if owner approves a paid-tier key)** | `gemini_tts` · `gemini-3.8-flash-tts` · `Charon`/`Orus` | Alternative timbre family if A/B are not right | Needs a paid-tier Google account/key; audio embeds SynthID; no new account/billing without explicit owner approval |
| Internal timing only | `macos` · `Daniel` | Free local timing template for edit planning | Not for final release |

**Does not include:** ElevenLabs or xAI voice (excluded in the prior owner decision); no new accounts or subscriptions.

## 3. Audition passages

Use two short passages so the owner hears both the emotional register and the technical terms. Total ~91 words per candidate (~40–45 s).

**Passage 1 — Opening A (36 words):**
> Some animals wait longer than others. In Malaysia, a rescue animal’s chance can turn on a photograph — and on how many strangers happen to stop. This is about the ones that wait for a second look.

**Passage 2 — Demonstration excerpt (55 words):**
> A gift to Kopi’s surgery: fifty ringgit, and a separate fifty ringgit match — the receipt keeps them apart, and says it is a simulation. A new rescued dog: the documented-care signal comes from rules; the advisory comparator sits beside it, clearly labelled, and never decides funding. An operator approves the need — and the books reconcile.

## 4. Blind audition protocol (reuse the Dead Reckoning bake-off)

1. Generate both passages for candidates A, B and (if authorized) D into `cache/tts/staging/` — never overwrite production cache.
2. Loudness-match every WAV to **−14.0 LUFS**, true peak ≤ −1.45 dBTP, 48 kHz 16-bit stereo PCM.
3. Randomise names to anonymous IDs (`A`–`C`) with a shuffled answer key; no provider names in filenames.
4. Transcribe each WAV independently with `whisper-1` (`temperature=0`); report WER, omissions, insertions, substitutions and pronunciation of the priority terms.
5. Owner listens blind and scores (1–5): warmth, documentary restraint, natural breath/pauses, pronunciation accuracy, cross-passage consistency, “would I trust this voice with this story?”.
6. Select one; record the choice in the workspace `narration.config.json`; keep the SHA-256 accepted cache. **Do not change voice mid-production.**

## 5. Estimated cost (no spend without approval)

Based on the Dead Reckoning pipeline report (verify current pricing before authorizing):

| Item | Estimate |
|---|---:|
| Blind audition (2 passages × 3 candidates, TTS + Whisper) | ~US$0.05–$0.15 |
| Full ~2:50 narration, Candidate A (`marin`) + Whisper verification | ~US$0.25–$0.35 |
| Full narration, Candidate B (`cedar`) + verification | ~US$0.05–$0.10 |
| Human narrator | not budgeted; owner decides separately |

**Recommended approval envelope:** **US$5.00 cap** for narration auditions + final synthesis + verification. No purchase, subscription or charge occurs until the owner approves Phase 5C.
