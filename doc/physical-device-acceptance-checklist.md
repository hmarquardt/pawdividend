# Owner physical-device acceptance checklist (UX-03)

**Phase 2D owner devices:** Google **Pixel 9a** (Android, Chrome; TalkBack for section C) and the **desktop browser** on the owner's machine (Chrome and/or Safari on macOS). Sections A–G below are written for those two devices; a second phone or browser is optional. Record which browser version you used on each.

**Why this exists:** automated Chromium emulation and headless accessibility probes pass (44 px targets, no horizontal overflow, ARIA tabs, computed contrast), but no real device, screen reader or first-time user has used PawDividend. **No accessibility waiver is approved and no physical-device validation is claimed.** This checklist is the smallest useful manual acceptance. It targets the anticipated audience of roughly five judges/reviewers.

Record: device, OS version, browser, tester initials, date, pass/fail, and a one-line note for anything surprising. A failure that blocks a core journey is a release blocker; cosmetic issues are recorded and accepted in writing by the owner.

## Preparation

1. Start the app: `uv run python scripts/run_pawdividend_app.py` (loopback) or use the approved hosted URL.
2. Open the URL in a fresh browser profile so the workspace is empty.
3. Keep one desktop browser open on the operator tab so you can approve needs during mobile tests.

## A. Pixel 9a — Android Chrome (portrait)

| # | Action | Expected | Pass/Fail |
|---|---|---|---|
| A1 | Open the URL on the phone | Page loads, simulated-only banner visible, no horizontal scroll | |
| A2 | Tap each tab in order | Tab switches; no layout jump; each tab shows its own content | |
| A3 | Donor: pick a need, type `12.50`, tap **Submit Sandbox Contribution** | Soft keyboard does not cover the amount field or submit button; receipt shows `Personal Gift (Donor Receipt Total): RM 12.50` and a separate sponsor line | |
| A4 | Rotate to landscape and back | Layout reflows, no overflow | |
| A5 | Use the device Back gesture | Page does not lose the workspace; state is preserved or recoverable by reload | |
| A6 | Tap **Export Ledger CSV** as operator | Text preview is readable; nothing is downloaded unexpectedly | |

## B. Desktop browser (owner's machine — Chrome, and Safari if available)

| # | Action | Expected | Pass/Fail |
|---|---|---|---|
| B1 | Open the URL in Safari | Fonts, colours and layout match Chrome; no console-only features missing | |
| B2 | Complete donor gift → receipt | Receipt renders; currency and watermark visible | |
| B3 | Switch to operator and run reconciliation | `PASS` shows with separate MYR and USD lines | |
| B4 | Resize window from wide to narrow | No overlap between header controls and tabs | |

## C. Screen reader (TalkBack on the Pixel 9a; VoiceOver on desktop if available)

| # | Action | Expected | Pass/Fail |
|---|---|---|---|
| C1 | Turn VoiceOver on and tab through the header | Role selector is announced with its label and current value | |
| C2 | Focus the tab bar and press Arrow Right | New tab is announced as selected and its panel is described | |
| C3 | Submit a donor gift | Receipt area is announced (live region) and the watermark text is read | |
| C4 | Trigger an error (e.g. amount larger than remaining need) | Error toast is announced and is actionable | |
| C5 | Read the donor receipt lines | It is clear that the sponsor match is **not** part of the donor's personal gift | |

## D. Keyboard-only navigation

| # | Action | Expected | Pass/Fail |
|---|---|---|---|
| D1 | Tab from page load | Skip link appears first and jumps to `#main` | |
| D2 | Tab through every control | Visible focus ring on every interactive element, logical order | |
| D3 | Operate tabs with Arrow keys | Arrow Right/Left changes tab and panel | |
| D4 | Complete a donor gift with keyboard only | Form submits; focus is not lost | |
| D5 | Open and dismiss any prompt (early close) | Escape cancels; focus returns to the invoking button | |

## E. New-user comprehension (one person who has not seen the product)

Ask the tester to think aloud. Do not explain first.

| # | Question / task | Expected | Pass/Fail |
|---|---|---|---|
| E1 | "What is this page for?" | Says it is a simulated charity fundraising sandbox with sponsor matching | |
| E2 | "Make a donation to a dog's medical need and tell me what you paid." | Completes without help; states the personal amount and that sponsor match is separate | |
| E3 | "As a sponsor, what happens to money you do not use?" | Answers: only consented, operator-authorised reversion to eligible needs, or retained | |
| E4 | "Where would you see the audit trail?" | Finds the operator tab and reconciliation PASS | |
| E5 | Anything they expected but could not find? | Record verbatim | |

## F. Receipt download and record keeping

| # | Action | Expected | Pass/Fail |
|---|---|---|---|
| F1 | Complete a gift and locate the receipt id | `RCPT-SIM-…` id and watermark visible on screen | |
| F2 | Annual statement (donor tab → View Annual Statement) | Shows net personal gifts grouped by currency; sponsor match listed as informational only | |
| F3 | Operator: Export Ledger CSV | CSV includes `currency` column; formula characters are neutralised | |
| F4 | Operator: Export JSON | `simulated_only: true`, watermark present, every ledger row carries a currency | |
| F5 | Print or save the receipt view (browser print) | Readable on paper; watermark present | |

## G. Complete workflows on the physical device

| # | Role journey | Pass/Fail |
|---|---|---|
| G1 | Rescuer: create an animal, submit a need, see it preselected | |
| G2 | Operator: approve the need, verify an organization | |
| G3 | Sponsor: preview direct grant vs match, activate a capped pool with consent | |
| G4 | Donor: fund the approved need, read the receipt, reload and confirm persistence | |
| G5 | Operator: close matching early with a reason, see `PASS` reconciliation, export | |
| G6 | Second browser profile: confirm the first workspace's campaign is invisible; reset only clears the second workspace | |

## Recording the outcome

- Copy this checklist into the release record and tick each line.
- A **failed core-journey item (A3, B2, C3, D4, E2, F2, G1–G5)** blocks a public link until fixed or waived in writing by the owner.
- Cosmetic issues are logged with a decision (fix now / accept).
- The result is attached to `reports/phase-2c-release-approval-packet.md` before any public URL is shared.
