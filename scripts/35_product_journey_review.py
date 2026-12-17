"""Phase 2D product acceptance journey review.

Starts the application on a loopback port with a temporary database, then walks
four personas (shelter administrator, matching sponsor, prospective donor,
competition judge) through complete journeys in Chromium, saving screenshots
and a JSON observation log. It changes nothing in the repository.
"""

from __future__ import annotations

import json
import socket
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright

from pawdividend.app import create_app

OUT_DIR = Path("artifacts/public/phase2d_journey_review")
SHOTS = OUT_DIR / "screenshots"
STEPS: list[dict] = []


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def shot(page, name: str) -> str:
    SHOTS.mkdir(parents=True, exist_ok=True)
    target = SHOTS / f"{name}.png"
    page.screenshot(path=str(target), full_page=False)
    return str(target)


def step(persona: str, name: str, page, note: str = "", selector: str | None = None) -> None:
    record = {"persona": persona, "step": name, "note": note, "screenshot": None}
    try:
        record["screenshot"] = shot(page, f"{persona}-{name}")
    except Exception as exc:  # pragma: no cover - defensive
        record["screenshot_error"] = str(exc)
    if selector:
        try:
            text = page.locator(selector).inner_text(timeout=3000)
            record["visible_text"] = text[:1800]
        except Exception as exc:  # pragma: no cover - defensive
            record["visible_text_error"] = str(exc)
    STEPS.append(record)



def run_journeys(browser, base_url: str) -> None:
    context = browser.new_context(viewport={"width": 1440, "height": 900})
    page = context.new_page()
    console_errors: list[str] = []
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("dialog", lambda d: d.accept())

    # --- Judge: first impression -------------------------------------------------
    page.goto(base_url, wait_until="networkidle")
    step("judge", "landing-desktop", page, "above-the-fold first impression", selector="#main")
    STEPS.append(
        {
            "persona": "judge",
            "step": "landing-metadata",
            "title": page.title(),
            "description": page.locator('meta[name="description"]').get_attribute("content"),
            "tabs": page.locator("button.tab-btn").all_inner_texts(),
            "default_role": page.locator("#role-select").input_value(),
        }
    )

    # --- Donor journey -----------------------------------------------------------
    page.locator("#role-select").select_option("usr_donor_1")
    page.wait_for_timeout(700)
    step("donor", "needs-grid", page, "eligible need cards", selector="#needs-grid")
    first_card = page.locator("#needs-grid button").first
    if first_card.count():
        first_card.click()
        page.wait_for_timeout(400)
    step("donor", "checkout-prefilled", page, "checkout after selecting a need", selector="#donor-checkout-aside")
    page.fill("#donate-amount", "25.00")
    page.dispatch_event("#donate-amount", "input")
    page.wait_for_timeout(300)
    step("donor", "gift-preview", page, "live gift preview text", selector="#donor-checkout-aside")
    page.click("#btn-submit-donation")
    page.wait_for_timeout(1400)
    step("donor", "receipt", page, "contribution receipt", selector="#receipt-output")

    # --- Sponsor journey ---------------------------------------------------------
    page.click("#tab-btn-sponsor")
    page.wait_for_timeout(400)
    step("sponsor", "form-default", page, "default sponsor form values", selector="#sponsor-form")
    page.click("#btn-preview-campaign")
    page.wait_for_timeout(900)
    step("sponsor", "preview", page, "direct grant vs match preview", selector="#sponsor-preview-box")
    page.click("#btn-create-campaign")
    page.wait_for_timeout(1100)
    step("sponsor", "campaign-list", page, "campaigns after activation", selector="#sponsor-campaigns-list")

    # --- Administrator (rescuer) journey -----------------------------------------
    page.click("#tab-btn-rescuer")
    page.locator("#role-select").select_option("usr_rescuer_1")
    page.wait_for_timeout(600)
    step("shelter", "intake-forms", page, "animal + need intake forms", selector="#panel-rescuer")
    page.click("#btn-create-animal")
    page.wait_for_timeout(1000)
    step("shelter", "intel-after-create", page, "intelligence preview after animal create", selector="#rescuer-intel-preview")
    page.click("#btn-submit-need")
    page.wait_for_timeout(1000)
    step("shelter", "need-submitted", page, "state after need submission", selector="#panel-rescuer")

    # --- Operator journey --------------------------------------------------------
    page.click("#tab-btn-operator")
    page.locator("#role-select").select_option("usr_operator_1")
    page.wait_for_timeout(1000)
    step("operator", "reconcile-kpis", page, "reconciliation KPI grid", selector="#reconcile-summary")
    step("operator", "pending-needs", page, "pending needs awaiting approval", selector="#operator-pending-needs")
    approve = page.locator("#operator-pending-needs button").first
    if approve.count():
        approve.click()
        page.wait_for_timeout(1000)
    step("operator", "after-approval", page, "after approving a need", selector="#operator-pending-needs")

    # --- Judge: research tab -----------------------------------------------------
    page.click("#tab-btn-research")
    page.wait_for_timeout(1300)
    step("judge", "research-panel", page, "allocation frontier + economics", selector="#panel-research")

    # --- Mobile spot check -------------------------------------------------------
    mobile = browser.new_context(viewport={"width": 412, "height": 915})
    mpage = mobile.new_page()
    mpage.goto(base_url, wait_until="networkidle")
    step("judge", "landing-mobile", mpage, "mobile first impression (412x915)", selector="#main")
    mpage.click("#tab-btn-sponsor")
    mpage.wait_for_timeout(500)
    step("sponsor", "form-mobile", mpage, "sponsor form on mobile", selector="#sponsor-form")
    mobile.close()

    STEPS.append({"persona": "all", "step": "console-errors", "errors": console_errors})
    context.close()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    port = free_port()
    base_url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(Path(tmp) / "journey_review.db")
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        time.sleep(1.5)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            run_journeys(browser, base_url)
            browser.close()
        server.should_exit = True
        thread.join(timeout=5)

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "app": "PawDividend local sandbox (simulation only)",
        "steps": STEPS,
    }
    (OUT_DIR / "journey_observations.json").write_text(json.dumps(payload, indent=2))
    print(f"wrote {OUT_DIR / 'journey_observations.json'} with {len(STEPS)} steps")


if __name__ == "__main__":
    main()
