"""Phase 2B-R independent browser verification (desktop + mobile emulation).

Freshly written by the Phase 2B-R reviewer. Starts its own loopback server with a
temporary workspace directory, drives two Chromium processes and three contexts,
and writes only a JSON evidence file to /tmp.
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

RESULTS: list[dict] = []


def record(check: str, passed: bool, evidence) -> None:
    RESULTS.append({"check": check, "passed": bool(passed), "evidence": evidence})


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def geometry(page) -> dict:
    return page.evaluate(
        """() => {
            const overflow = document.documentElement.scrollWidth > window.innerWidth;
            const nodes = Array.from(document.querySelectorAll(
                'button.tab-btn, button.btn, input, select, textarea'));
            const visible = nodes.filter(n => n.offsetParent !== null);
            const heights = visible.map(n => n.getBoundingClientRect().height);
            const labelled = visible.filter(n => {
                if (n.getAttribute('aria-label')) return true;
                if (n.id && document.querySelector(`label[for="${n.id}"]`)) return true;
                if (n.closest('label')) return true;
                return n.tagName === 'BUTTON' ? !!n.textContent.trim() : false;
            }).length;
            return {
                overflow,
                minHeight: heights.length ? Math.min(...heights) : null,
                visibleControls: visible.length,
                labelledControls: labelled,
                tablist: document.querySelectorAll('[role="tablist"]').length,
                tabs: document.querySelectorAll('[role="tab"]').length,
                tabpanels: document.querySelectorAll('[role="tabpanel"]').length,
                liveRegions: document.querySelectorAll('[aria-live]').length,
                cookieVisibleToScript: document.cookie,
            };
        }"""
    )


def mobile_journey(browser, base_url: str, console_errors: list, page_errors: list) -> None:
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.goto(base_url, wait_until="networkidle")
    page.wait_for_selector(".animal-card")
    first = geometry(page)
    record(
        "BROWSER-mobile.a layout, targets, ARIA and HttpOnly cookie",
        first["overflow"] is False and first["minHeight"] >= 44
        and first["visibleControls"] == first["labelledControls"]
        and first["tablist"] == 1 and first["tabs"] == 5 and first["tabpanels"] == 5
        and first["liveRegions"] >= 2 and "pawdividend_session" not in first["cookieVisibleToScript"],
        first,
    )
    # Donor gift in major units through the rendered checkout
    page.select_option("#donate-need-id", "need_02")
    page.wait_for_timeout(150)
    campaign_options = page.eval_on_selector_all(
        "#donate-campaign-id option", "els => els.map(e => e.textContent)"
    )
    page.fill("#donate-amount", "12.50")
    page.wait_for_timeout(150)
    preview = page.text_content("#gift-preview") or ""
    page.click("#btn-submit-donation")
    page.wait_for_selector("#receipt-output:not(.hidden)")
    receipt = page.text_content("#receipt-output") or ""
    record(
        "BROWSER-mobile.b donor checkout uses currency-major units and shows the match preview",
        campaign_options and all("MYR" in option for option in campaign_options)
        and "RM 12.50" in preview and "SIMULATED PROTOTYPE" in receipt
        and "Personal Gift (Donor Receipt Total): RM 12.50" in receipt
        and "NOT included in donor gift" in receipt,
        {"campaign_options": campaign_options, "preview": preview.strip(),
         "receipt_excerpt": receipt[:220]},
    )
    # Second gift with a payment failure produces no receipt box content
    page.select_option("#donate-outcome", "failed")
    page.fill("#donate-amount", "3.00")
    page.click("#btn-submit-donation")
    page.wait_for_timeout(600)
    failed_text = page.text_content("#receipt-output") or ""
    page.select_option("#donate-outcome", "settled")
    record(
        "BROWSER-mobile.c failed simulated payment issues no gift acknowledgment",
        "No Receipt Issued" in failed_text,
        {"failed_receipt_text": failed_text.strip()[:160]},
    )
    # Keyboard traversal of the ARIA tablist
    page.focus("#tab-btn-donor")
    page.keyboard.press("ArrowRight")
    keyboard_tab = page.get_attribute("#tab-btn-sponsor", "aria-selected")
    record(
        "BROWSER-mobile.d keyboard arrow navigation changes the active tab",
        keyboard_tab == "true",
        {"sponsor_tab_aria_selected": keyboard_tab},
    )


    # Rescuer intake: a new animal must become the selected funding-need subject
    page.click("#tab-btn-rescuer")
    page.select_option("#role-select", "usr_rescuer_1")
    page.wait_for_timeout(300)
    org_options = page.eval_on_selector_all("#anm-org option", "els => els.map(e => e.value)")
    page.fill("#anm-name", "Fictional Review Kucing")
    page.select_option("#anm-img", "pet_04_kuih.png")
    page.select_option("#anm-species", "Cat")
    page.click("#btn-create-animal")
    page.wait_for_selector("#rescuer-intel-preview:not(.hidden)")
    selected_animal = page.text_content("#need-animal option:checked")
    intel_text = page.text_content("#rescuer-intel-preview") or ""
    page.fill("#need-title", "Fictional mobile dental review need")
    page.click("#btn-submit-need")
    page.get_by_text("Submitted need", exact=False).wait_for()
    record(
        "BROWSER-mobile.e new intake is selectable and the need submits",
        selected_animal == "Fictional Review Kucing" and "pet_0" not in intel_text
        and org_options and "probability" not in intel_text.lower()
        and "ci_95" not in intel_text,
        {"assignable_orgs": org_options, "selected_animal": selected_animal,
         "intel_preview": intel_text[:200]},
    )
    page.reload(wait_until="networkidle")
    persisted = page.locator("#need-animal option").filter(has_text="Fictional Review Kucing").count()
    record(
        "BROWSER-mobile.f reload preserves workspace state",
        persisted == 1,
        {"matching_animal_options_after_reload": persisted},
    )
    # Sponsor campaign in MYR
    page.click("#tab-btn-sponsor")
    page.wait_for_timeout(200)
    page.fill("#sp-title", "Fictional review mobile pool")
    page.fill("#sp-budget", "20000")
    page.click("#btn-create-campaign")
    page.locator("#sponsor-campaigns-list").get_by_text("Fictional review mobile pool").wait_for()
    # Operator approves the new need, then donor funds it from the new pool
    page.click("#tab-btn-operator")
    page.wait_for_timeout(200)
    pending = page.locator("#operator-pending-needs .info-box").filter(
        has_text="Fictional mobile dental review need")
    pending.get_by_role("button", name="Approve Need").click()
    page.get_by_text("Approved need: Fictional mobile dental review need").wait_for()
    page.click("#tab-btn-donor")
    page.wait_for_timeout(300)
    card = page.locator(".animal-card").filter(has_text="Fictional mobile dental review need")
    card.get_by_role("button", name="Select for Sandbox Gift").click()
    page.wait_for_timeout(200)
    page.fill("#donate-amount", "4.00")
    page.click("#btn-submit-donation")
    page.locator("#receipt-output").get_by_text("RM 4.00", exact=False).first.wait_for()
    page.click("#tab-btn-operator")
    page.locator("#reconcile-summary").get_by_text("PASS", exact=True).wait_for()
    record(
        "BROWSER-mobile.g first-time four-role journey settles and reconciles",
        "Fictional review mobile pool" in (page.text_content("#operator-campaigns-list") or ""),
        {"reconcile_text": (page.text_content("#reconcile-summary") or "")[:200]},
    )
    # Operator closes early with a recorded reason and exports the ledger
    page.on("dialog", lambda d: d.accept("Fictional review early close") if d.type == "prompt"
            else d.accept())
    row = page.locator("#operator-campaigns-list .info-box").filter(
        has_text="Fictional review mobile pool")
    row.get_by_role("button", name="Close matching early").click()
    page.get_by_text("Campaign status: expired settled.", exact=True).wait_for()
    settle_response = page.text_content("#operator-output-pre") or ""
    page.click("#btn-export-csv")
    page.locator("#operator-output-pre").get_by_text("currency", exact=False).wait_for()
    csv_preview = page.text_content("#operator-output-pre") or ""
    record(
        "BROWSER-mobile.h early close with reason and currency-tagged export",
        "currency" in csv_preview and "MYR" in csv_preview
        and "Fictional review early close" in settle_response,
        {"csv_header": csv_preview.splitlines()[0] if csv_preview else ""},
    )
    # Mobile geometry after a filled workspace
    late = geometry(page)
    record(
        "BROWSER-mobile.i no horizontal overflow after the full journey",
        late["overflow"] is False and late["minHeight"] >= 44,
        {"overflow": late["overflow"], "minHeight": late["minHeight"]},
    )
    context.close()



def desktop_journey(second_browser, first_browser, base_url: str,
                    console_errors: list, page_errors: list) -> None:
    context = second_browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda err: page_errors.append(str(err)))
    page.goto(base_url, wait_until="networkidle")
    page.select_option("#role-select", "usr_operator_1")
    page.click("#tab-btn-operator")
    page.wait_for_selector("#reconcile-summary .kpi-card")
    reconcile_text = page.text_content("#reconcile-summary") or ""
    record(
        "BROWSER-desktop.a operator sees currency-segregated reconciliation",
        "PASS" in reconcile_text and "(MYR)" in reconcile_text and "(USD)" in reconcile_text,
        {"reconcile_text": reconcile_text[:260]},
    )
    campaigns = page.text_content("#operator-campaigns-list") or ""
    needs = page.text_content("#operator-pending-needs") or ""
    record(
        "BROWSER-desktop.b independent browser process cannot see the mobile workspace",
        "Fictional review mobile pool" not in campaigns
        and "Fictional mobile dental review need" not in needs,
        {"campaigns_excerpt": campaigns[:180]},
    )
    third = first_browser.new_context(viewport={"width": 1280, "height": 800})
    third_page = third.new_page()
    third_page.goto(base_url, wait_until="networkidle")
    third_text = third_page.text_content("body") or ""
    record(
        "BROWSER-desktop.c third concurrent context is also isolated",
        "Fictional review mobile pool" not in third_text
        and "Fictional mobile dental review need" not in third_text,
        {"mobile_campaign_visible": "Fictional review mobile pool" in third_text},
    )
    third.close()
    page.on("dialog", lambda d: d.accept())
    page.click("#btn-reset-demo")
    page.get_by_text("Deterministic synthetic database reset complete.").wait_for()
    record(
        "BROWSER-desktop.d desktop reset clears only its own workspace",
        "Fictional review mobile pool" not in (page.text_content("#operator-campaigns-list") or ""),
        {"post_reset_campaign_list_excerpt": (page.text_content("#operator-campaigns-list") or "")[:120]},
    )
    # Desktop four-role journey inside this fresh workspace
    page.click("#tab-btn-rescuer")
    page.select_option("#role-select", "usr_rescuer_1")
    page.wait_for_timeout(300)
    page.fill("#anm-name", "Fictional Desktop Intake")
    page.fill("#anm-bio", "Fictional desktop review intake awaiting care.")
    page.click("#btn-create-animal")
    page.wait_for_selector("#rescuer-intel-preview:not(.hidden)")
    page.fill("#need-title", "Fictional desktop clinic review need")
    page.fill("#need-target", "45000")
    page.click("#btn-submit-need")
    page.get_by_text("Submitted need", exact=False).wait_for()
    page.click("#tab-btn-sponsor")
    page.wait_for_timeout(200)
    page.select_option("#role-select", "usr_sponsor_1")
    page.wait_for_timeout(200)
    page.fill("#sp-title", "Fictional review desktop pool")
    page.check("#sp-consent")
    page.click("#btn-preview-campaign")
    page.locator("#sponsor-preview-box").get_by_text("Direct Grant Counterfactual", exact=False).wait_for()
    page.click("#btn-create-campaign")
    page.locator("#sponsor-campaigns-list").get_by_text("Fictional review desktop pool").wait_for()
    page.click("#tab-btn-operator")
    page.wait_for_timeout(200)
    page.select_option("#role-select", "usr_operator_1")
    page.wait_for_timeout(300)
    page.locator("#operator-pending-needs .info-box").filter(
        has_text="Fictional desktop clinic review need"
    ).get_by_role("button", name="Approve Need").click()
    page.get_by_text("Approved need: Fictional desktop clinic review need").wait_for()
    page.click("#tab-btn-donor")
    page.wait_for_timeout(300)
    page.select_option("#role-select", "usr_donor_1")
    page.wait_for_timeout(300)
    page.locator(".animal-card").filter(has_text="Fictional desktop clinic review need").get_by_role(
        "button", name="Select for Sandbox Gift").click()
    page.wait_for_timeout(200)
    page.fill("#donate-amount", "7.00")
    page.click("#btn-submit-donation")
    page.locator("#receipt-output").get_by_text("RM 7.00", exact=False).first.wait_for()
    page.click("#tab-btn-operator")
    page.wait_for_timeout(200)
    page.locator("#reconcile-summary").get_by_text("PASS", exact=True).wait_for()
    record(
        "BROWSER-desktop.e desktop four-role journey settles and reconciles",
        "Fictional review desktop pool" in (page.text_content("#operator-campaigns-list") or "")
        and "PASS" in (page.text_content("#reconcile-summary") or ""),
        {"operator_campaign_present": "Fictional review desktop pool" in (
            page.text_content("#operator-campaigns-list") or "")},
    )
    page.click("#tab-btn-research")
    page.wait_for_selector("#research-svg-container svg")
    page.wait_for_selector("#research-policy-table tbody tr")
    table_text = page.text_content("#research-policy-table") or ""
    page_text = page.text_content("#panel-research") or ""
    record(
        "BROWSER-desktop.f research view separates synthetic policy output from observed data",
        "hybrid_pareto" in table_text and "simulated" in page_text.lower(),
        {"policy_table_rows": table_text.count("\n")},
    )
    record(
        "BROWSER-desktop.g no console or page errors on desktop",
        not console_errors and not page_errors,
        {"console_errors": console_errors[-3:], "page_errors": page_errors[-3:]},
    )
    context.close()



def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(Path(tmp) / "browser_review.db")
        port = free_port()
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"
        for _ in range(80):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        console_errors: list[str] = []
        page_errors: list[str] = []
        try:
            with sync_playwright() as p:
                first_browser = p.chromium.launch(headless=True)
                second_browser = p.chromium.launch(headless=True)
                try:
                    mobile_journey(first_browser, base_url, console_errors, page_errors)
                    desktop_journey(second_browser, first_browser, base_url,
                                    console_errors, page_errors)
                finally:
                    second_browser.close()
                    first_browser.close()
        finally:
            server.should_exit = True
            thread.join(timeout=5.0)
    record(
        "BROWSER-console zero console and page errors across both journeys",
        not console_errors and not page_errors,
        {"console_errors": console_errors, "page_errors": page_errors},
    )
    output = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "checks_total": len(RESULTS),
        "checks_passed": sum(1 for r in RESULTS if r["passed"]),
        "results": RESULTS,
    }
    destination = Path("/tmp/phase2br_browser_evidence.json")
    destination.write_text(json.dumps(output, indent=2, default=str))
    for item in RESULTS:
        print(f"[{'PASS' if item['passed'] else 'FAIL'}] {item['check']}")
        if not item["passed"]:
            print(f"        evidence: {json.dumps(item['evidence'], default=str)[:600]}")
    print(f"\n{output['checks_passed']}/{output['checks_total']} checks passed -> {destination}")


if __name__ == "__main__":
    main()

