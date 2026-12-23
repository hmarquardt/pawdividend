# Phase 6F — YouTube upload package (approved film)

**Status:** uploaded by the owner on 2026-12-19 — **https://youtu.be/YerEHjC2dlo**; public visibility and embedding re-verified 2026-12-23 (`isUnlisted: false`, `playableInEmbed: true`, length 175 s, matching title). The package below is retained as the upload record. The film is approved without revisions; the official competition requirements (Submission Requirements page) require a **YouTube walkthrough video of 3 minutes or less** in the Kaggle Media Gallery, and reviewers use the video to screen the Top-100 shortlist, so it must be easy to watch and honest.

**Video file (approved candidate):** `~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` — 1920×1080, 30 fps, H.264 High, **2:55.10**, 81.3 MB, burned-in English captions plus embedded subtitle track.

**Thumbnail (1280×720):** `reports/phase-6f-youtube/thumbnail-1280x720.jpg` (copy at `~/pawdividend-video/out/youtube-thumbnail-1280x720.jpg`; PNG master `~/pawdividend-video/out/youtube-thumbnail-1280x720.png`) — taken from the film's own opening title card (“Care, not popularity.”, fictional AI-generated animal with on-image AI disclosure).

**Caption file:** `~/pawdividend-video/out/captions.srt` (46 cues; copy committed at `reports/phase-6e-video/captions.srt`).

## 1. Title (pick one; ≤ 100 characters)

**Recommended:** `PawDividend — Care, not popularity: AI-planned pet-care fundraising (AI Fur Good)` (86 characters)

Alternatives:
- `PawDividend: care, not popularity — sponsor-matched pet care, planned with ML` (78)
- `PawDividend — a working, open-source pet rescue fundraising workspace (AI Fur Good)` (83)

Avoid all-caps, clickbait, urgent-suffering framing, and words like “revolutionary”, “guaranteed”, “saves lives”.

## 2. Description (paste as-is; links are the public release targets)

```
A two-minute-fifty-five-second short film about a simple idea: an animal should not lose its chance at care because it attracts less attention.

PawDividend is an open-source, simulation-only fundraising workspace built for PetFinder.my's AI Fur Good hackathon by Elastic Banana. Needs are ordered by documented care — not photo appeal — a sponsor can match gifts 1:1 up to a cap with consent-based reversion of unused funds, every simulated gift and match posts to an auditable ledger, and a machine-learning Care Runway Planner helps a rescuer turn a care-duration estimate plus their own daily cost into an editable fundraising target.

The film shows the research behind the product (including results that did not work and were left out of the product), the live working demo, and the honest limits of a US-shelter dataset that is not a Malaysian validation.

CHAPTERS
0:00 The Second Look
0:15 What the records showed
0:26 What did not hold
0:40 The care runway model
0:59 One minute on Kaggle
1:12 Care first, by design
1:30 Donor: one named need
1:42 Sponsor: two futures
1:54 Rescuer: the Care Runway Planner
2:14 When information is insufficient
2:29 Operator: the books reconcile
2:36 Care, not popularity

LINKS
Live simulation demo: https://pawdividend.elasticbanana.com/
Code (MIT) and documentation (CC BY 4.0): https://github.com/hmarquardt/pawdividend
Competition notebook (Kaggle, CPU-only, reproducible): https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release
Competition dataset: https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release

WHAT IS REAL AND WHAT IS SIMULATED
- Working product: the deployed simulation at the link above — donor, sponsor, rescuer, operator and research views, isolated workspaces, exports and reconciliation.
- Simulated: all money, payments and receipts. Live fundraising is disabled by design (live payment is refused; official tax-receipt flags are constrained to zero). Receipts are watermarked as simulated and not valid for tax filing.
- AI narration: the voice-over is synthetic.
- AI-generated images: every animal shown is a fictional AI-generated portrait, labelled on screen. No real pet or third-party photograph is used.
- Care Runway Planner: trained only on public Austin (public domain), Long Beach (CC BY 4.0) and Louisville (PDDL) shelter records — 180,371 episodes across three US cities. Reported validation: adoption AUROC 0.8154 vs 0.5757 statistical baseline; care-duration error 16.89 vs 21.75 days; compact 336 KB model, no paid API. It is a US planning estimate, not a Malaysian prediction; on Dallas it fails base-rate calibration (documented); low-information profiles abstain and offer manual budgeting; the operator sets the final target.
- The model never decides eligibility, priority, ranking, matching or funding.

We do not claim that PawDividend raises more money, increases adoption or improves welfare outcomes — none of that has been measured.

Built for the PetFinder.my AI Fur Good competition (2026–2027). Film: 2:55. Narration and music are original/AI-generated for the project.
```

## 3. Tags

`PetFinder.my`, `AI Fur Good`, `PawDividend`, `animal welfare`, `pet rescue`, `fundraising`, `machine learning`, `survival analysis`, `Kaggle notebook`, `open source`, `Elastic Banana`

## 4. Upload instructions (YouTube Studio)

1. Go to **studio.youtube.com** → **Create** (camera icon) → **Upload videos** (or drag the MP4 in). Sign in as the channel owner.
2. Select `~/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` (81.3 MB, 2:55.10). Wait for processing to finish; confirm the preview plays and the burned-in captions are visible.
3. **Title & description:** paste the title and description above. Confirm the chapter list starts at `0:00` and has at least three chapters with a `0:00` first entry (YouTube may show chapters automatically).
4. **Thumbnail:** in the video details → **Thumbnail** → **Upload file** → `reports/phase-6f-youtube/thumbnail-1280x720.jpg` (1280×720, 109 KB, well under the 2 MB limit). Do not use an auto-generated frame.
5. **Playlist:** optional (e.g. “AI Fur Good 2027”). **Audience:** “No, it is not made for kids.” **Age restriction:** no.
6. **Subtitles:** under **Subtitles** → choose **English (United States)** → **Add** → **Upload file** → select `~/pawdividend-video/out/captions.srt` → **With timing** → set as default if offered. The film also carries burned-in captions, so the video is legible without relying on YouTube captions.
7. **Altered content disclosure (required by YouTube):** answer **Yes** to “Contains altered or synthetic content” and paste: *“Contains realistic AI-generated images of fictional animals and a synthetic narrator voice. All money and payments shown are simulated; no real animals or real transactions are depicted.”* Do not claim the images are photographic.
8. **Visibility:** start **Unlisted** for owner review and checks. When the owner is ready to submit the competition entry, set **Public** (or keep Unlisted only if you accept that a Kaggle Media Gallery embedding may require visibility — public is recommended so judges can watch it in the Media Gallery without friction). Do **not** make it Private at submission.
9. **Comments:** either allow (recommended, no moderation needed for a demo) or disable; do not enable “Hold potentially inappropriate comments” alone.
10. **Save**, then play the uploaded video end-to-end once in an incognito window at 100% volume to check video and audio.
11. Copy the video URL (`https://youtu.be/<id>`) and fill the remaining placeholders:
    - `reports/phase-5a-final-writeup.md` → “Try it” section `Video:` line
    - `reports/phase-5a-judge-readme.md` → “Try it and read it” section `Demo video (≤ 3 minutes)` line (and then install it as `README.md` — see `reports/phase-6f-release-and-submission-checklist.md`)
    - The Kaggle Writeup Media Gallery (attach as a YouTube link) and the cover image.

## 5. Media Gallery checklist (Kaggle Writeup)

- **Cover image:** `reports/phase-6f-youtube/thumbnail-1280x720.jpg` (or the film title card).
- **YouTube video:** the uploaded URL (≤ 3 min).
- **Product screenshots:** from `artifacts/public/phase6c_production_screenshots/` — recommended set: `1280-planner-complete.png`, `1280-planner-abstain.png`, `1280-manual-budget.png`, `1280-portrait-intake.png`, `1280-target-accepted-edited.png`, `1280-operator-approved.png`, `1280-sponsor-backed-receipt.png`, `1280-operator-reconcile.png` (all live production captures of revision 06cb9ab6).
- Keep the Kaggle Writeup text ≤ 1,500 words and confirm all four links (live demo, GitHub, notebook, video) resolve before pressing Submit.
