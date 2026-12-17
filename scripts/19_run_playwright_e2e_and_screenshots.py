"""Workstream 10: Playwright headless Chromium E2E test & fictional screenshot generator."""

from __future__ import annotations

import socket
import tempfile
import threading
import time
from pathlib import Path
from typing import Any

import uvicorn
from playwright.sync_api import sync_playwright

from aifurgood.config import ARTIFACTS_PUBLIC_DIR
from aifurgood.governance import save_json, utc_now_iso
from pawdividend.app import create_app


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def run_playwright_e2e(capture_screenshots: bool = True) -> dict[str, Any]:
    """Run full mobile + desktop browser journeys, accessibility checks, and screenshot capture."""
    screenshots_dir = ARTIFACTS_PUBLIC_DIR / "phase2b_screenshots"
    if capture_screenshots:
        screenshots_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        app = create_app(db_path=Path(tmpdir) / "e2e_sandbox.db")
        port = _find_free_port()
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()

        # Wait until local server listens cleanly
        base_url = f"http://127.0.0.1:{port}"
        for _ in range(50):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)

        console_errors: list[str] = []
        page_errors: list[str] = []

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)

                # 1. MOBILE VIEWPORT (390x844) JOURNEYS
                mobile_ctx = browser.new_context(viewport={"width": 390, "height": 844})
                page = mobile_ctx.new_page()
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda err: page_errors.append(str(err)))

                page.goto(base_url, wait_until="networkidle")
                page.wait_for_selector(".animal-card")

                # Verify zero horizontal overflow & minimum tap targets on mobile
                mobile_metrics = page.evaluate(
                    """() => {
                        const overflow = document.documentElement.scrollWidth > window.innerWidth;
                        const btns = Array.from(document.querySelectorAll('button.tab-btn, button.btn'));
                        const minTap = Math.min(...btns.filter(b => b.offsetParent !== null).map(b => b.getBoundingClientRect().height));
                        return { overflow, minTap };
                    }"""
                )
                assert mobile_metrics["overflow"] is False, f"Mobile horizontal overflow detected: {mobile_metrics}"
                assert mobile_metrics["minTap"] >= 43.0, f"Tap target too small: {mobile_metrics['minTap']}"

                if capture_screenshots:
                    page.screenshot(path=str(screenshots_dir / "mobile_donor_browse.png"), full_page=False)

                # Mobile Donor Contribution -> Receipt
                page.select_option("#donate-need-id", "need_01")
                page.select_option("#donate-campaign-id", "cmp_malaysia_overlooked")
                page.fill("#donate-amount", "40.00")
                page.click("#btn-submit-donation")
                page.wait_for_selector("#receipt-output:not(.hidden)")
                receipt_txt = page.text_content("#receipt-output") or ""
                assert "SIMULATED PROTOTYPE" in receipt_txt
                assert "Personal Gift (Donor Receipt Total): RM 40.00" in receipt_txt
                if capture_screenshots:
                    page.locator("#receipt-output").scroll_into_view_if_needed()
                    page.screenshot(path=str(screenshots_dir / "mobile_donor_receipt.png"), full_page=False)

                # Keyboard navigation test on ARIA tabs: ArrowRight moves to Sponsor Builder
                page.focus("#tab-btn-donor")
                page.keyboard.press("ArrowRight")
                assert page.get_attribute("#tab-btn-sponsor", "aria-selected") == "true"

                # Mobile Sponsor Preview & Campaign Activation
                page.select_option("#role-select", "usr_sponsor_1")
                page.wait_for_timeout(200)
                page.click("#btn-preview-campaign")
                page.locator("#sponsor-preview-box").get_by_text("Direct Grant Counterfactual", exact=False).wait_for()
                if capture_screenshots:
                    page.screenshot(path=str(screenshots_dir / "mobile_sponsor_builder.png"), full_page=False)

                # Mobile Rescuer Profile Creation
                page.click("#tab-btn-rescuer")
                page.select_option("#role-select", "usr_rescuer_1")
                page.wait_for_timeout(200)
                page.fill("#anm-name", "Pelangi (Playwright Fictional)")
                page.click("#btn-create-animal")
                page.wait_for_selector("#rescuer-intel-preview:not(.hidden)")
                if capture_screenshots:
                    page.screenshot(path=str(screenshots_dir / "mobile_rescuer_intake.png"), full_page=False)
                created = page.locator("#need-animal option:checked")
                assert created.text_content() == "Pelangi (Playwright Fictional)"
                page.fill("#need-title", "Fictional mobile intake treatment")
                page.click("#btn-submit-need")
                page.get_by_text("Submitted need", exact=False).wait_for()
                page.reload(wait_until="networkidle")
                assert page.locator("#need-animal option").filter(has_text="Pelangi").count() == 1
                page.click("#tab-btn-sponsor")
                page.fill("#sp-title", "Mobile-only sponsor campaign")
                page.click("#btn-create-campaign")
                page.locator("#sponsor-campaigns-list").get_by_text("Mobile-only sponsor campaign", exact=False).wait_for()
                page.click("#tab-btn-operator")
                pending = page.locator("#operator-pending-needs .info-box").filter(has_text="Fictional mobile intake treatment")
                pending.get_by_role("button", name="Approve Need").click()
                page.get_by_text("Approved need: Fictional mobile intake treatment").wait_for()
                page.click("#tab-btn-donor")
                card = page.locator(".animal-card").filter(has_text="Fictional mobile intake treatment")
                card.get_by_role("button", name="Select for Sandbox Gift").click()
                page.fill("#donate-amount", "2.00")
                page.click("#btn-submit-donation")
                page.locator("#receipt-output").get_by_text("RM 2.00", exact=False).first.wait_for()
                page.click("#tab-btn-operator")
                page.locator("#reconcile-summary").get_by_text("PASS", exact=True).wait_for()
                page.on("dialog", lambda dialog: dialog.accept("Fictional operator close") if dialog.type == "prompt" else dialog.accept())
                mobile_campaign = page.locator("#operator-campaigns-list .info-box").filter(
                    has_text="Mobile-only sponsor campaign",
                )
                mobile_campaign.get_by_role("button", name="Close matching early").click()
                page.get_by_text("Campaign status: expired settled.", exact=True).wait_for()
                page.locator("#reconcile-summary").get_by_text("PASS", exact=True).wait_for()
                page.click("#btn-export-csv")
                page.locator("#operator-output-pre").get_by_text("currency", exact=False).wait_for()

                # 2. DESKTOP VIEWPORT (1280x800) OPERATOR & RESEARCH DASHBOARD
                second_browser = p.chromium.launch(headless=True)
                desk_ctx = second_browser.new_context(viewport={"width": 1280, "height": 800})
                dpage = desk_ctx.new_page()
                dpage.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                dpage.on("pageerror", lambda err: page_errors.append(str(err)))

                dpage.goto(base_url, wait_until="networkidle")
                dpage.select_option("#role-select", "usr_operator_1")
                dpage.click("#tab-btn-operator")
                dpage.wait_for_selector("#reconcile-summary .kpi-card")
                rec_text = dpage.text_content("#reconcile-summary") or ""
                assert "PASS" in rec_text and "(MYR)" in rec_text and "(USD)" in rec_text
                assert dpage.locator("#operator-campaigns-list").get_by_text("Mobile-only sponsor campaign", exact=False).count() == 0
                assert dpage.locator("#operator-pending-needs").get_by_text("Fictional mobile intake treatment", exact=False).count() == 0
                second_context = browser.new_context()
                cpage = second_context.new_page()
                cpage.goto(base_url, wait_until="networkidle")
                assert cpage.get_by_text("Mobile-only sponsor campaign", exact=False).count() == 0
                dpage.on("dialog", lambda dialog: dialog.accept())
                dpage.click("#btn-reset-demo")
                dpage.get_by_text("Deterministic synthetic database reset complete.").wait_for()
                page.reload(wait_until="networkidle")
                assert page.locator("#operator-campaigns-list").get_by_text("Mobile-only sponsor campaign", exact=False).count() == 1
                second_context.close()
                if capture_screenshots:
                    dpage.screenshot(path=str(screenshots_dir / "desktop_operator_reconciliation.png"), full_page=False)
                dpage.click("#tab-btn-rescuer")
                dpage.fill("#anm-name", "Desktop Fictional Intake")
                dpage.click("#btn-create-animal")
                dpage.locator("#need-animal option:checked").filter(has_text="Desktop Fictional Intake").wait_for(state="attached")
                dpage.fill("#need-title", "Desktop fictional clinic visit")
                dpage.click("#btn-submit-need")
                dpage.get_by_text("Submitted need", exact=False).wait_for()
                dpage.click("#tab-btn-sponsor")
                dpage.fill("#sp-title", "Desktop-only sponsor campaign")
                dpage.click("#btn-create-campaign")
                dpage.locator("#sponsor-campaigns-list").get_by_text("Desktop-only sponsor campaign", exact=False).wait_for()
                dpage.click("#tab-btn-operator")
                dpage.locator("#operator-pending-needs .info-box").filter(
                    has_text="Desktop fictional clinic visit",
                ).get_by_role("button", name="Approve Need").click()
                dpage.get_by_text("Approved need: Desktop fictional clinic visit").wait_for()
                dpage.click("#tab-btn-donor")
                dpage.locator(".animal-card").filter(has_text="Desktop fictional clinic visit").get_by_role(
                    "button", name="Select for Sandbox Gift",
                ).click()
                dpage.fill("#donate-amount", "3.00")
                dpage.click("#btn-submit-donation")
                dpage.locator("#receipt-output").get_by_text("RM 3.00", exact=False).first.wait_for()
                dpage.click("#tab-btn-operator")
                dpage.locator("#reconcile-summary").get_by_text("PASS", exact=True).wait_for()

                dpage.click("#tab-btn-research")
                dpage.wait_for_selector("#research-svg-container svg")
                dpage.wait_for_selector("#research-policy-table tbody tr")
                table_txt = dpage.text_content("#research-policy-table") or ""
                assert "hybrid_pareto" in table_txt
                if capture_screenshots:
                    dpage.screenshot(path=str(screenshots_dir / "desktop_impact_dashboard.png"), full_page=False)
                desk_ctx.close()
                second_browser.close()
                mobile_ctx.close()
                browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=5.0)

    assert console_errors == [], f"Browser console errors: {console_errors}"
    assert page_errors == [], f"Browser uncaught page errors: {page_errors}"

    summary = {
        "generated_utc": utc_now_iso(),
        "mobile_viewport": "390x844",
        "desktop_viewport": "1280x800",
        "mobile_metrics": mobile_metrics,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "independent_browser_processes": 2,
        "concurrent_browser_contexts": 3,
        "cross_session_reset_preserved_mobile_campaign": True,
        "mobile_roles_completed": ["rescuer", "sponsor", "operator", "donor"],
        "desktop_roles_completed": ["rescuer", "sponsor", "operator", "donor"],
        "screenshots": sorted(p.name for p in screenshots_dir.glob("*.png")) if capture_screenshots else [],
    }
    if capture_screenshots:
        save_json(ARTIFACTS_PUBLIC_DIR / "phase2b_ui_e2e_summary.json", summary)
    return summary


if __name__ == "__main__":
    import json

    print(json.dumps(run_playwright_e2e(capture_screenshots=False), indent=2))
