# 05 — Production browser capture checklist

**Target:** live simulation at https://pawdividend.elasticbanana.com/ (current deployed code `66a73a1`; confirm `/version.json` commit at capture time). **Viewport:** 1920×1080, deviceScaleFactor 1, 30 fps capture, browser zoom 100%, fresh private context per shot. **Tooling reuse:** adapt `~/dead-reckoning-video/video/scripts/capture_site.py` (Playwright Chromium, injected cursor overlay, per-scene clips, `capture-manifest.json`) rather than writing a new capture stack.

## 0. Pre-flight (all must pass before recording)

- [ ] `curl -s https://pawdividend.elasticbanana.com/api/health` → 200 with `"mode": "sandbox_simulated_only"`, `"live_fundraising_enabled": false`.
- [ ] `https://pawdividend.elasticbanana.com/version.json` (no-cache) matches the expected deployed commit.
- [ ] Fresh private browser context (no cookies, no localStorage); wait for workspace initialization (animal cards rendered).
- [ ] Simulation strip visible; `#rescuer-intel-preview` hidden initially; no console/page errors (ignore Cloudflare RUM beacon only).
- [ ] Confirm seed expectations from `/api/bootstrap`: **Kopi (Fictional)** — “Hind-limb fracture stabilization surgery”, target 85000 cents, funded 20000, **remaining 65000 (RM 650)**; active MYR campaign “Overlooked Senior & Regional Medical Fund” pool 120000 / cap 10000 / consent on; US campaign consent off.
- [ ] `#role-select` options present: `usr_donor_1`, `usr_sponsor_1`, `usr_rescuer_1`, `usr_operator_1`.
- [ ] Browser notifications off; OS Do Not Disturb on; screen size stable; record at 1080p (upscale/mux at 1920×1080).
- [ ] Never click **Reset this workspace** on camera; never change roles mid-capture without a cut.

## 1. Capture shots (exact IDs; text is the on-screen wording)

| Clip | Scene / shot | Action sequence | Required frame to hold | Length |
|---|---|---|---|---:|
| `C-01` | S5 shot 17 | Open `/` → wait for `#needs-grid` cards → click the **“Support this need”** button on the **Kopi (Fictional)** card (need_03) → the checkout/mobile-aside panel opens → fill `#donate-amount` with `50.00` → pause. | The **match preview** line showing a 1:1 match of RM 50 while the pool is open; simulation banner visible. | 9 s |
| `C-02` | S5 shot 18 | Click `#btn-submit-donation` → wait for `#receipt-output:not(.hidden)` → scroll it into view → hold. | Receipt line **Personal Gift (Donor Receipt Total): RM 50.00**, separate **Sponsor Matched Separately** line, and watermark **SIMULATED PROTOTYPE ACKNOWLEDGMENT**. | 6 s |
| `C-03` | S5 shot 19 | Switch `#role-select` → `usr_sponsor_1`; open Sponsor tab; click `#btn-preview-campaign`; wait for `#sponsor-preview-box` to show **Direct Grant Counterfactual**; hover the `#sp-consent` checkbox (leave it checked) and pause. | The direct-grant vs match preview and the consent checkbox together; no Reset click. | 6 s |
| `C-04` | S5 shot 20 | Switch role → `usr_rescuer_1`; open Rescuer tab; use prefilled **Harimau (Demo Fictional)** (Dog, 30 months, Penang, default bio and portrait) → click `#btn-create-animal` → wait for `#rescuer-intel-preview:not(.hidden)` → scroll preview into view; then click `#btn-submit-need` with the prefilled **Clinic Wound Flush & Antibiotic Course** (RM 350; quote `SIM-VET-QUOTE-101.pdf`). | The preview showing **Documented-care rules signal** and the **Advisory comparator (Austin, TX comparison data)** line with the exact sentence “Research comparison only: it never sets eligibility, priority or funding.” | 6 s |
| `C-05` | S5 shot 21 | Switch role → `usr_operator_1`; open Operator tab; show the pending list — first the unverified organisation with the disabled **“Blocked: verify organisation first”** button → then approve Harimau’s pending need (**Approve Need**) → wait for success toast and scroll `#reconcile-summary` into view. | **Reconciliation PASS** with **MYR** and **USD** groups; success feedback for the approved need. | 5 s |

**Optional capture for the shortened/extended edit:** `C-06` operator **Export Ledger CSV** hover (do not download) and `C-07` a 390×844 mobile inline-checkout capture (vertical panel) for social clips.

## 2. Capture craft

- Use the Dead Reckoning cursor-overlay technique (a soft 24 px ring, 140 ms ease) and smooth scroll steps; never jitter.
- One action every 1.2–2.0 s; slow, deliberate; pause on the evidence line for at least 1.2 s so the editor can hold it.
- Capture each clip separately in a fresh context so state is deterministic; record a matching PNG screenshot of the hold frame for QA/thumbnails.
- Do **not** capture the audit log, browser chrome, devtools, the Cloudflare RUM beacon error, or any prompt/dialog not listed above.
- If a toast appears that is not expected (other than the deliberate blocked-approval line), stop, reset the workspace, and re-record.

## 3. Manifest and post-checks

- [ ] Write `capture-manifest.json`: `captured_at_utc`, base URL, `/version.json` commit, health JSON, seed fingerprint (counts / Kopi remaining), per-clip filename, duration, viewport, console-error list, SHA-256.
- [ ] Extract 2 QA frames per clip; confirm the simulation banner or disclaimer is visible wherever money or an animal appears.
- [ ] Confirm no capability token, cookie, localStorage value, email address or other personal data appears in screenshots/clips or logs (the demo contains only fictional seed data).
- [ ] Confirm the `C-02` receipt is watermarked and `C-04` shows the advisory label verbatim; if not, do not use the clip.

## 4. Fallback

- If the live host is unavailable or a beat misbehaves, record the same beats against a **local** run (`python scripts/run_pawdividend_app.py`) and label the footage “recorded on a local simulation run”. The story still works with `C-01`, `C-02`, `C-04` and `C-05`.
- Never fabricate UI footage or edit a result into existence; if a clip cannot be captured, cut the shot and adjust the narration timing.
