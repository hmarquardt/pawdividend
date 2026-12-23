# Phase 6G — final submission package (YouTube + Kaggle Writeup)

> **Phase 6H closeout check (2026-12-23):** fresh verification passed (live demo 43/43 API + 25/25 runtime + 64/64 browser; 162 tests; release/git/archive/privacy/revision gates; YouTube public and embeddable). No submission has been made; owner final review and submission remain. See `reports/phase-6h-submission-readiness-closeout.md`.

**Date:** 2026-12-19 · **Status: YouTube video uploaded (https://youtu.be/YerEHjC2dlo, 2026-12-19) and inserted into the public README, judge README and write-up; the Kaggle Writeup has not been created and nothing has been submitted — owner final review and submission pending.** The public GitHub repository, public Kaggle release dataset and public release notebook are live (see `reports/phase-6g-public-release.md`). Remaining owner steps: create the single Kaggle Writeup with the copy-ready text and attachments → owner final review → submit before **2027-02-28 23:59 UTC**.

## 1. Where everything is (exact paths)

| Item | Exact local path |
|---|---|
| **Approved film (MP4, 2:55.10, 1920×1080, 30 fps, H.264 High/yuv420p/bt709, AAC 192k 48 kHz stereo, burned-in captions + embedded subtitle track, +faststart, 81.3 MB)** | `/Users/hmarquardt/pawdividend-video/out/pawdividend-care-not-popularity-candidate.mp4` |
| **YouTube thumbnail (1280×720 JPG, 109 KB)** — from the film’s own opening title card | `/Users/hmarquardt/pawdividend-video/out/youtube-thumbnail-1280x720.jpg` (committed copy: `reports/phase-6f-youtube/thumbnail-1280x720.jpg`; PNG master `/Users/hmarquardt/pawdividend-video/out/youtube-thumbnail-1280x720.png`) |
| Captions (SRT, 46 cues) for YouTube subtitles | `/Users/hmarquardt/pawdividend-video/out/captions.srt` (committed copy: `reports/phase-6e-video/captions.srt`) |
| Contact sheet (12 scenes, 4×3) for the Media Gallery | `/Users/hmarquardt/pawdividend-video/out/pawdividend-contact-sheet.png` (committed copy: `reports/phase-6e-video/contact-sheet.jpg`) |
| Product screenshots for Media Gallery (live production, revision `06cb9ab6`) | `artifacts/public/phase6c_production_screenshots/` — recommended: `1280-planner-complete.png`, `1280-planner-abstain.png`, `1280-manual-budget.png`, `1280-portrait-intake.png`, `1280-target-accepted-edited.png`, `1280-operator-approved.png`, `1280-sponsor-backed-receipt.png`, `1280-operator-reconcile.png` |
| **Copy-ready Kaggle write-up** (body between BEGIN/END markers, 1,414 words) | `reports/phase-6g-writeup-copy-ready.md` (source: `reports/phase-5a-final-writeup.md`, 1,461 words incl. title/note) |
| Full YouTube upload package (title, description, tags, Studio steps, AI disclosure text) | `reports/phase-6f-youtube-upload-package.md` |
| Release record / URLs | `reports/phase-6g-public-release.md` |
| Final narration script / timed storyboard | `reports/phase-6e-video/final-narration-script.md` (workspace: `/Users/hmarquardt/pawdividend-video/production/final-script.md`) · `reports/phase-6e-video/final-storyboard.md` (workspace `~/pawdividend-video/production/final-storyboard.md`) |

## 2. YouTube upload — final package summary

**Recommended title:** `PawDividend — Care, not popularity: AI-planned pet-care fundraising (AI Fur Good)`
**Description, tags, chapters and exact Studio steps:** §2–§4 of `reports/phase-6f-youtube-upload-package.md` (all links in it are the live public release URLs).
**Chapters (from the film):** 0:00 The Second Look · 0:15 What the records showed · 0:26 What did not hold · 0:40 The care runway model · 0:59 One minute on Kaggle · 1:12 Care first, by design · 1:30 Donor: one named need · 1:42 Sponsor: two futures · 1:54 Rescuer: the Care Runway Planner · 2:14 When information is insufficient · 2:29 Operator: the books reconcile · 2:36 Care, not popularity.
**Required settings:** thumbnail = the file above; subtitles = `captions.srt` (English, with timing); audience = **not made for kids**; **Altered content disclosure = Yes** with the prepared text (“Contains realistic AI-generated images of fictional animals and a synthetic narrator voice. All money and payments shown are simulated…”); visibility **Unlisted → Public** before submission; do not leave Private.
**Runtime:** 2:55.10 — within the official “3 minutes or less”.

## 3. YouTube URL — inserted (2026-12-19)

Uploaded video: **https://youtu.be/YerEHjC2dlo** (title “PawDividend — Care, not popularity: AI-planned pet-care fundraising (AI Fur Good)”, 2:55.10). The URL is now in `README.md`, `reports/phase-5a-judge-readme.md`, `reports/phase-5a-final-writeup.md` and `reports/phase-6g-writeup-copy-ready.md`; committed and pushed to `main`.

## 4. Kaggle Writeup creation (owner; single entry)

1. https://www.kaggle.com/competitions/petfinder-ai-fur-good → **Writeups → New Writeup**.
2. **Title:** the suggested title from `reports/phase-6g-writeup-copy-ready.md`.
3. **Body:** paste the text between `--- BEGIN WRITE-UP BODY ---` and `--- END WRITE-UP BODY ---` from `reports/phase-6g-writeup-copy-ready.md` (1407 words; the editor word count must stay ≤ 1,500).
4. **Project Files:** attach the public notebook **`hmarquardt/pawdividend-competition-notebook-release`** (version 1, status COMPLETE).
5. **Project Link:** live demo https://pawdividend.elasticbanana.com/ and GitHub https://github.com/hmarquardt/pawdividend.
6. **Media Gallery:** YouTube video URL, cover image `reports/phase-6f-youtube/thumbnail-1280x720.jpg`, and the recommended product screenshots listed in §1.
7. Confirm no credentials/API keys appear anywhere (the text and notebook are checked; none do).
8. Save the draft; verify all public links in an incognito window: live demo, GitHub, Kaggle notebook, Kaggle dataset and the YouTube video (https://youtu.be/YerEHjC2dlo).
9. **Owner final review → Submit** before **2027-02-28 23:59 UTC**. One submission per team; the Writeup can still be edited/resubmitted until the deadline, but unsubmitted drafts are not judged.

## 5. Final checklist before pressing Submit

- [ ] YouTube video is Public (not Private) and ≤ 3 minutes (2:55.10); thumbnail and captions set; AI disclosure = Yes.
- [ ] Write-up body ≤ 1,500 words; video URL https://youtu.be/YerEHjC2dlo present; live demo + GitHub + notebook + dataset + video links resolve unauth.
- [ ] Attached notebook is `hmarquardt/pawdividend-competition-notebook-release` (v1 COMPLETE, public, CPU, internet off).
- [ ] Media Gallery has video, cover image and product screenshots.
- [ ] Live demo responds: `GET /api/health` → `live_fundraising_enabled: false`, `mode: sandbox_simulated_only`.
- [ ] No credentials anywhere in the Writeup or attached notebook.
- [ ] Repository remains public; release dataset and notebook remain public; original private research assets remain private.

**Stopped before the competition submission** — the owner submits after final review with the YouTube URL in place.
