# Hosted demonstration plan (candidate — not deployed)

**Status: plan only.** No hosting exists yet. This plan assumes the recommended Fly.io host in `doc/hosting-recommendation.md` (≈ US$3–5/month) is approved; the fallback is a local run plus the notebook and the recorded video.

## Audience and lifetime

About five judges, bursty traffic, a 6–10 week window. Capacity is already sized for that: per-client session cap 3, 6 workspace creations/min, 1,800 s expiring workspaces, 24 workspaces in total. No changes are needed for the demo.

## URLs and what a judge sees

| URL | Purpose |
|---|---|
| `https://pawdividend.elasticbanana.com/` | The workspace (donor landing) |
| `/api/health` | 200 JSON for the platform health check |
| `/version.json` | Commit and build identity |
| `/robots.txt` | `Disallow: /` while the demo is live (no indexing) |

## Pre-flight on the morning of publication

1. From the deployed host: donor gift → receipt shows `RCPT-SIM` id and separate sponsor line.
2. Rescuer profile creation shows both the rules signal and the advisory comparator sentence.
3. Operator reconciliation reads **PASS**.
4. A second browser (private window) shows a fresh workspace.
5. `http://` redirects to `https://`; cookies show `Secure`; `curl -I` on `/api/bootstrap` shows the hardened headers.
6. `/version.json` `commit` equals the release manifest commit.

## Guided judge walkthrough (8 minutes, if asked live)

Use the same sequence as the storyboard: donor gift on Kopi → receipt → sponsor preview → sponsor activation → create Harimau → advisory panel → submit need → operator approval → early close with reason → reconciliation PASS → Impact & Economics tab. Then open the notebook and compare the metrics.

## Judge scenario data (deterministic, resets on demand)

| Element | Value |
|---|---|
| Donor | Amira H. (MYR) |
| Active MYR pool | Overlooked Senior & Regional Medical Fund — sponsor Kancil Pet Nutrition CSR, RM 1,200 pool, RM 100 cap per gift, reversion consent on |
| Active USD pool | US Partner Preventive & Stomatitis Demo — US$ 400, no reversion consent |
| Settled example | Nov–Dec Closed Sabah/Penang Reversion Settlement Demo (shows a settled campaign and reversion grants) |
| Featured need | Kopi (fictional cat) — hind-limb fracture surgery, RM 850 target, RM 200 funded, RM 650 remaining |
| New profile | Harimau (Demo Fictional), dog, 30 months, Penang, synthetic portrait A |
| New need | Clinic Wound Flush & Antibiotic Course, RM 350 |
| Blocked example | Johor Unverified Demo Rescue — approval blocked until verified |

## If something goes wrong during judging

| Symptom | Response |
|---|---|
| Machine restarted | Sessions are disposable; judges reload and the deterministic seed is back |
| Rate limit (`Retry-After`) | Wait the stated seconds; caps are per client, not global |
| Any live-money question | "Live fundraising, real payments and official receipts are locked in this build; the write-up explains the production path." |
| Host down permanently | Fall back to the recorded video and the local run commands in the README; note the change in the submission comments |

## What is deliberately absent

- No analytics script (deferred), no cookies beyond the session, no external calls, no database service, no backups.
- No uptime guarantee; this is a demonstration, not a service.
