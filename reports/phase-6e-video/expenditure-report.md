# Phase 6E — production expenditure report

**Budget ceiling:** US$5.00 cumulative · **Basis:** content-addressed spend ledger `~/pawdividend-video/cache/tts/spend-ledger.json` (estimated from returned token usage and published rates; not an invoice reconciliation) · **No new subscriptions, accounts, paid music or paid compute.** Kaggle CPU execution was on the free notebook tier.

## Summary

| Item | USD |
|---|---:|
| Prior spend (Phase 5C blind voice auditions: Marin, Onyx, Cedar + whisper verification) | 0.112682 |
| **Phase 6E new spend** | **0.614418** |
| **Cumulative tracked spend** | **0.727100** |
| **Remaining under US$5.00 ceiling** | **4.272900** |

## Phase 6E breakdown

| Component | Provider / model / voice | USD | Notes |
|---|---|---:|---|
| Final narration synthesis (12 scenes, Marin) | OpenAI Realtime `gpt-realtime-2.1` / `marin` (audio output) | 0.576268 | Includes strict-verification retries/rejected takes: scene-03 (3 attempts; "randomised"/"won"), scene-04 (2; "US" → "u s"), scene-06 (2; "need" → "mead"), scene-09 (3; "three hundred and fifty" → "350"), scene-12 (3; "CC BY"/"plain"), plus re-synthesis after the three text revisions |
| Independent transcription verification | OpenAI `whisper-1` (transcribe) | 0.038150 | Every attempt transcribed; 12/12 accepted scenes finished at WER 0.0000 (13 total accepted+rejected attempts tracked) |
| Soundtrack B — Small Acts, Big Difference (175.10 s) | Original procedural synthesis (no API) | 0.00 | 100% original; no samples, no purchase |
| Live production capture, graphics, mastering, Remotion render, QA | Local tooling | 0.00 | No paid services or compute |

## Ledger integrity

- Ledger entries: **66** (14 prior audition entries = $0.112682; **52 Phase 6E entries** = $0.614418).
- Phase 6E entries are Marin synthesis ($0.576268) and whisper transcription ($0.038150); no other providers were called in this phase.
- The narration verifier enforces zero substitutions/insertions/omissions; rejected takes are quarantined and never used. Their cost is included above.
- All spending stayed well below the US$5.00 ceiling; no approval was required for new services because none were purchased.
