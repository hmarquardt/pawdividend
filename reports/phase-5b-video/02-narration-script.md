# 02 — Polished complete narration script

**Version:** Phase 5B preproduction (2026-12-18) · **Uses Opening A (“The Second Look”)** · **Total runtime:** 2:50 (170 s) · **Spoken words:** 291 · **Speech time:** ~138 s · **Breathing room:** ~32 s (about 19% of the film).

**Direction to the narrator:** warm, quiet, unhurried, documentary. Speak as if telling one person a true story. Do not sell. Never dramatise suffering. Let the pauses breathe. The picture carries the emotion; the voice carries the evidence.

Symbols: `//` = short breath (0.35–0.5 s) · `[pause]` = 1.0–1.5 s · **bold** = light emphasis only.

## Scene 1 — Opening: “The wait” (0:00–0:24 · speech 0:03–0:21 · 36 words)

> Some animals wait longer than others. // In Malaysia, a rescue animal’s chance can turn on a photograph — and on how many strangers happen to stop. // [pause] // This is about the ones that wait for a **second look**.

*If Opening B is chosen, replace this scene with the Sequence B narration from `01-opening-sequences.md` and start Scene 2 at 0:27.*

## Scene 2 — Discovery: “What the records showed” (0:24–0:50 · speech 0:26–0:46 · 39 words)

> We started with the adoption and engagement records from PetFinder.my. // Two signals stood out: an animal’s history and its photograph both carried information about how long it might wait. // [pause] // Not a verdict. Not a fate. A **pattern** worth understanding.

## Scene 3 — Research: “What survived — and what did not” (0:50–1:26 · speech 0:52–1:24 · 70 words)

> Some hypotheses held. // Pre-outcome traits and image embeddings ranked historical adoption difficulty well above baseline. // Some did not: twelve handcrafted photo-quality flags failed to beat the mean. // And in a large randomised direct-mail experiment, personalised donor targeting never reliably beat a simple one-to-one match — so we did not ship it. // [pause] // A counterfactual showed why consent matters: a capped match only beats a direct grant if unused funds reach the **rescuer**.

## Scene 4 — Solution: “Care first, by design” (1:26–2:00 · speech 1:28–1:54 · 55 words)

> PawDividend is what remained. // A shelter adds a documented need. An operator checks the evidence. A sponsor caps a one-to-one pool. A donor gives to one named need; the ledger shows where every ringgit goes. // [pause] // With the sponsor’s consent, unused funds become grants to other approved needs — chosen by documented care, with a rotation penalty.

## Scene 5 — Demonstration: “Follow one need” (2:00–2:32 · speech 2:02–2:28 · 55 words)

> A gift to Kopi’s surgery: fifty ringgit, and a separate fifty ringgit match — the receipt keeps them apart, and says it is a simulation. // [pause] // A new rescued dog: the documented-care signal comes from rules; the advisory comparator sits beside it, clearly labelled, and never decides funding. // An operator approves the need — and the books **reconcile**.

## Scene 6 — Conclusion: “An open platform” (2:32–2:50 · speech 2:33–2:49 · 36 words)

> This is a simulation, built to be adopted: open source, MIT code and CC BY documentation, with an operator toolkit. // [pause] // Try it today. And the next time a plain-looking animal waits, look twice. // [pause] // **Care, not popularity.**

---

## Timing and breathing-room table

| Scene | Picture window | Speech window | Words | Speech rate (wpm) | Non-speech time in scene |
|---|---|---|---:|---:|---:|
| 1 Opening | 0:00–0:24 | 0:03–0:21 | 36 | ~120 | ~6 s |
| 2 Discovery | 0:24–0:50 | 0:26–0:46 | 39 | ~117 | ~6 s |
| 3 Research | 0:50–1:26 | 0:52–1:24 | 70 | ~131 | ~4 s + title beat |
| 4 Solution | 1:26–2:00 | 1:28–1:54 | 55 | ~127 | ~6 s |
| 5 Demonstration | 2:00–2:32 | 2:02–2:28 | 55 | ~127 | ~6 s |
| 6 Conclusion | 2:32–2:50 | 2:33–2:49 | 36 | ~135 | ~2 s + end-card tail |
| **Total** | **2:50** | **~138 s** | **291** | **~127 avg** | **~32 s** |

## Pronunciation and phrasing guide

| Term | Say |
|---|---|
| PawDividend | “PAW-dih-vih-dend” |
| PetFinder.my | “Pet-finder dot my” |
| Malaysia | “muh-LAY-zhuh” |
| ringgit | “RING-git” |
| Kopi | “KOH-pee” |
| PetFinder.my records / Austin | Keep the “my” in PetFinder.my clear; “AW-stin” |
| one-to-one | “one-to-one” (not “one-to-won”) |
| CC BY | “C-C B-Y” |

## What the narrator must never say

No “the AI predicts”, “guaranteed match”, “doubles your money”, “raises more”, “gets animals adopted faster”, “tax-deductible”, “official receipt”, “real donations”, “we proved”. The word **simulation** must be heard at least once (Scene 5) and shown on screen throughout the demo. The three evidence qualifiers — historical, simulated, estimated — belong on screen, not necessarily in the voice.

## Voice-generation and verification (reuse the proven Dead Reckoning pipeline)

- **Closed-loop verification is mandatory:** synthesize per scene → independently transcribe with `whisper-1` → compare against the canonical script → reject omissions, insertions, substitutions and consequential pronunciation slips → retry selectively (max 3) → cache only accepted audio by SHA-256. Use the proven approach in `~/dead-reckoning-video/video/scripts/narration_verifier.py` and `tts_engine.py`.
- **Canonical checks for this script:** numeric tokens (“one-to-one”, “fifty ringgit”), the phrase “never decides funding”, and the closing line “Care, not popularity.”
- **Budget cap:** see `10-workspace-tooling-and-budget.md`. No paid synthesis runs until the owner authorizes Phase 5C.
