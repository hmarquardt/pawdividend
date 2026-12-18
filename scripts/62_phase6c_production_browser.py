#!/usr/bin/env python3
"""Phase 6C — production browser acceptance against the public deployment.

Drives https://pawdividend.elasticbanana.com/ in real Chromium: fresh + returning desktop
and mobile sessions; corrected Care Runway Planner (complete target, sensitivity
abstention, manual budgeting, stale invalidation), portrait-based intake, corrected
adoption label, target acceptance/editing, operator approval, sponsor-backed contribution
and operator reconciliation. Captures screenshots and a JSON evidence file.
"""
from __future__ import annotations

import argparse
import json
import math
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "artifacts" / "public" / "phase6c_production_browser_evidence.json"
DEFAULT_SHOTS = ROOT / "artifacts" / "public" / "phase6c_production_screenshots"
TABS = ("donor", "sponsor", "rescuer", "operator", "research")
NEED_TITLE = "Phase 6C browser care need"


class Recorder:
    def __init__(self) -> None:
        self.checks: list[dict] = []

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.checks.append({"name": name, "passed": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".strip())
        return bool(ok)


def _console_filter(m, bucket: list[str]) -> None:
    if m.type == "error" and "static.cloudflareinsights.com" not in m.text:
        bucket.append(m.text)


def _wait_workspace(page, rec: Recorder, ctx_name: str, timeout: int = 60000) -> None:
    page.wait_for_selector("#needs-grid .animal-card", timeout=timeout)
    cards = page.locator("#needs-grid .animal-card").count()
    rec.check(f"{ctx_name}: workspace booted (animal cards rendered)", cards >= 8, f"cards={cards}")
    rec.check(f"{ctx_name}: served page is the interactive build (no static-preview marker)",
              page.evaluate("!document.querySelector('meta[name=\"pawdividend-static-preview\"]')"))


def _hero_checks(page, rec: Recorder, ctx_name: str) -> None:
    rec.check(f"{ctx_name}: hero heading visible",
              page.locator("#hero-heading").is_visible()
              and "Care, not popularity" in page.locator("#hero-heading").inner_text())
    hero = None
    deadline = time.time() + 15
    while time.time() < deadline:
        hero = page.evaluate("(() => { const img = document.querySelector('#panel-donor img'); return img ? {complete: img.complete, w: img.naturalWidth} : null; })()")
        if hero and hero["complete"] and hero["w"] >= 800:
            break
        page.wait_for_timeout(250)
    rec.check(f"{ctx_name}: hero photograph rendered", bool(hero and hero["complete"] and hero["w"] >= 800), str(hero))


def _navigate_all_sections(page, rec: Recorder, ctx_name: str, shots: Path | None = None, prefix: str = "") -> None:
    for key in TABS:
        page.click(f"#tab-btn-{key}")
        page.wait_for_timeout(200)
        rec.check(f"{ctx_name}: navigation -> {key}",
                  page.locator(f"#panel-{key}").is_visible()
                  and page.get_attribute(f"#tab-btn-{key}", "aria-selected") == "true")
        if shots is not None and prefix and key in ("sponsor", "operator", "research"):
            page.screenshot(path=str(shots / f"{prefix}-{key}.png"))
    page.click("#tab-btn-donor")
    page.wait_for_timeout(150)


def _wait_receipt(page, timeout: int = 30000) -> str:
    deadline = time.time() + timeout / 1000.0
    while time.time() < deadline:
        try:
            text = page.locator("#receipt-output").inner_text().strip()
            if len(text) > 40:
                return text
        except Exception:
            pass
        page.wait_for_timeout(250)
    raise TimeoutError("receipt did not render")


def _wait_plan_text(page, needle: str, timeout: int = 30000) -> str:
    deadline = time.time() + timeout / 1000.0
    while time.time() < deadline:
        try:
            text = page.locator("#plan-output").inner_text()
            if needle in text:
                return text
        except Exception:
            pass
        page.wait_for_timeout(200)
    raise TimeoutError(f"planner output did not contain {needle!r}")


def expected_adoption_pct() -> int:
    """Expected UI label for the default form inputs (Dog, 30 months, mixed/stray unknown)."""
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from pawdividend.advisory import AdoptionOutcomeComparator
    scored = AdoptionOutcomeComparator().score(
        species="Dog", age_months=30.0, is_mixed_breed=None, is_stray_intake=None)
    return int(math.floor(float(scored["adopted_within_30d_probability"]) * 100 + 0.5))


def _create_animal_with_portrait(page, rec: Recorder, ctx_name: str, shots: Path, prefix: str) -> str:
    page.click("#tab-btn-rescuer")
    page.select_option("#role-select", "usr_rescuer_1")
    page.wait_for_timeout(500)
    rec.check(f"{ctx_name}: planner panel visible with operator-supplied daily cost in currency units",
              page.locator("#care-runway-panel").is_visible()
              and page.locator("#plan-currency").inner_text().strip() in {"MYR", "USD"}
              and page.input_value("#plan-daily-cost") == "25.00")
    page.fill("#anm-name", "Bintang Phase 6C (Fictional)")
    page.select_option("#anm-img", "pet_01_bintang.png")
    page.click("#btn-create-animal")
    page.wait_for_selector("#rescuer-intel-preview:not(.hidden)", timeout=30000)
    preview = page.locator("#rescuer-intel-preview").inner_text()
    rec.check(f"{ctx_name}: portrait-based intake succeeded and preview rendered",
              "Profile saved: Bintang Phase 6C (Fictional)" in preview)
    expected_pct = expected_adoption_pct()
    rec.check(f"{ctx_name}: corrected adoption label ({expected_pct}% adopted within 30 days)",
              f"about {expected_pct}% adopted within 30 days" in preview
              and "Research comparison only" in preview,
              preview[-260:])
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-portrait-intake.png"), full_page=False)
    return preview


def _planner_complete_and_edit(page, rec: Recorder, ctx_name: str, shots: Path, prefix: str) -> None:
    page.select_option("#plan-species", "Dog")
    page.fill("#plan-age", "30")
    page.select_option("#plan-intake", "Stray")
    page.select_option("#plan-condition", "Normal")
    page.select_option("#plan-mixed", "true")
    page.select_option("#plan-neutered", "true")
    page.fill("#plan-daily-cost", "25.00")
    page.select_option("#plan-scenario", "typical")
    with page.expect_response(lambda response: "/api/research/care-runway" in response.url, timeout=60000):
        page.click("#btn-plan-runway")
    page.wait_for_timeout(200)
    text = _wait_plan_text(page, "Suggested target")
    rec.check(f"{ctx_name}: complete profile recommends a target with a visible formula",
              "Suggested target = 14 days × RM 25.00/day = RM 350.00" in text
              and "You supplied daily care cost: RM 25.00/day" in text
              and "not a model estimate" in text)
    rec.check(f"{ctx_name}: horizon wording shown (84-day horizon, intake not remaining care)",
              "restricted to the 84-day horizon" in text
              and "not remaining care time" in text)
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-planner-complete.png"), full_page=False)
    apply = page.locator("#plan-output button").filter(has_text="Use suggested target")
    rec.check(f"{ctx_name}: explicit suggested-target acceptance button present", apply.count() == 1)
    apply.click()
    page.wait_for_timeout(250)
    rec.check(f"{ctx_name}: accepted suggested target fills the need target (35000 cents)",
              page.input_value("#need-target") == "35000", page.input_value("#need-target"))
    page.fill("#need-target", "42000")
    rec.check(f"{ctx_name}: target remains operator-editable after acceptance",
              page.input_value("#need-target") == "42000")
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-target-accepted-edited.png"), full_page=False)


def _planner_abstention_and_manual(page, rec: Recorder, ctx_name: str, shots: Path, prefix: str) -> None:
    page.select_option("#plan-mixed", "")
    with page.expect_response(lambda response: "/api/research/care-runway" in response.url, timeout=60000):
        page.click("#btn-plan-runway")
    page.wait_for_timeout(200)
    text = _wait_plan_text(page, "No model-generated target recommended")
    rec.check(f"{ctx_name}: partial material sensitivity abstains from a model target",
              "Sensitivity to missing inputs" in text
              and "manual target selection is required" in text
              and page.locator("#plan-output button").filter(has_text="Use suggested target").count() == 0)
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-planner-abstain.png"), full_page=False)
    page.fill("#plan-manual-days", "30")
    page.wait_for_timeout(150)
    formula = page.locator("#plan-manual-formula").inner_text()
    rec.check(f"{ctx_name}: manual budgeting formula shown in currency units",
              "30 days × RM 25.00/day = RM 750.00" in formula, formula)
    page.click("#btn-plan-manual-apply")
    page.wait_for_timeout(200)
    rec.check(f"{ctx_name}: manual budget applies 75000 cents to the need target",
              page.input_value("#need-target") == "75000", page.input_value("#need-target"))
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-manual-budget.png"), full_page=False)
    # Invalidate stale recommendations when daily cost changes.
    with page.expect_response(lambda response: "/api/research/care-runway" in response.url, timeout=60000):
        page.click("#btn-plan-runway")
    page.wait_for_timeout(300)
    _wait_plan_text(page, "No model-generated target recommended")
    page.fill("#plan-daily-cost", "30.50")
    page.wait_for_timeout(300)
    rec.check(f"{ctx_name}: changing daily cost invalidates the stale recommendation",
              page.locator("#plan-output").is_hidden() and page.locator("#plan-stale-note").is_visible())
    rec.check(f"{ctx_name}: manual formula updates with the new daily cost",
              "30 days × RM 30.50/day = RM 915.00" in page.locator("#plan-manual-formula").inner_text())
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-planner-stale.png"), full_page=False)
    # Restore a valid target and submit the need for operator approval.
    page.fill("#plan-daily-cost", "25.00")
    page.fill("#need-target", "35000")
    page.fill("#need-title", NEED_TITLE)
    page.click("#btn-submit-need")
    page.get_by_text("Submitted need", exact=False).wait_for(timeout=30000)
    rec.check(f"{ctx_name}: need submitted for operator approval", True)
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-need-submitted.png"), full_page=False)


def _operator_approve_gift_reconcile(page, rec: Recorder, ctx_name: str, shots: Path, prefix: str) -> None:
    page.select_option("#role-select", "usr_operator_1")
    page.wait_for_timeout(400)
    page.click("#tab-btn-operator")
    pending = page.locator("#operator-pending-needs .info-box").filter(has_text=NEED_TITLE)
    pending.first.wait_for(timeout=30000)
    pending.first.get_by_role("button", name="Approve Need").click()
    page.get_by_text(f"Approved need: {NEED_TITLE}").wait_for(timeout=30000)
    rec.check(f"{ctx_name}: operator approved the planner-priced need", True)
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-operator-approved.png"), full_page=False)

    page.select_option("#role-select", "usr_donor_1")
    page.wait_for_timeout(500)
    page.click("#tab-btn-donor")
    card = page.locator("#needs-grid .animal-card").filter(has_text=NEED_TITLE)
    card.first.wait_for(timeout=30000)
    card.first.get_by_role("button").first.click()
    page.wait_for_selector("#donate-form", state="visible", timeout=15000)
    page.wait_for_function("document.querySelectorAll('#donate-campaign-id option').length > 0", timeout=15000)
    values = page.evaluate("Array.from(document.querySelectorAll('#donate-campaign-id option')).map(o => o.value)")
    if "cmp_malaysia_overlooked" in values:
        page.select_option("#donate-campaign-id", "cmp_malaysia_overlooked")
    page.fill("#donate-amount", "10.00")
    page.wait_for_timeout(250)
    preview = page.locator("#gift-preview").inner_text()
    rec.check(f"{ctx_name}: donor preview shows sponsor match available",
              "sponsor match" in preview.lower() and "RM 0.00" not in preview, preview)
    page.click("#btn-submit-donation")
    receipt = _wait_receipt(page)
    rec.check(f"{ctx_name}: sponsor-backed contribution produced a simulated receipt with separate match",
              "Personal Gift (Donor Receipt Total): RM 10.00" in receipt
              and "Sponsor Matched Separately (NOT included in donor gift): RM 10.00" in receipt
              and "SIMULATED PROTOTYPE" in receipt)
    rec.check(f"{ctx_name}: receipt claims no official tax receipt", "Official Tax Receipt" not in receipt)
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-sponsor-backed-receipt.png"), full_page=False)

    page.select_option("#role-select", "usr_operator_1")
    page.wait_for_timeout(500)
    page.click("#tab-btn-operator")
    page.wait_for_selector("#reconcile-summary .kpi-card", timeout=30000)
    summary = page.locator("#reconcile-summary").inner_text()
    rec.check(f"{ctx_name}: operator reconciliation PASS with MYR + USD groups after sponsor-backed gift",
              "PASS" in summary.upper() and "MYR" in summary and "USD" in summary,
              summary.replace("\n", " | ")[:200])
    if shots is not None and prefix:
        page.screenshot(path=str(shots / f"{prefix}-operator-reconcile.png"), full_page=False)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="https://pawdividend.elasticbanana.com/")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--screenshots", type=Path, default=DEFAULT_SHOTS)
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    shots = args.screenshots
    shots.mkdir(parents=True, exist_ok=True)
    rec = Recorder()
    started = time.time()

    import urllib.request
    def _fetch_json(url: str) -> dict:
        request = urllib.request.Request(
            url, headers={"User-Agent": "pawdividend-phase6c-browser-check/1.0", "Cache-Control": "no-cache"})
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read())
    version = _fetch_json(base + "/version.json")
    health = _fetch_json(base + "/api/health")
    rec.check("deployment: version.json is sandbox_simulated_only",
              version.get("mode") == "sandbox_simulated_only", str(version.get("mode")))
    rec.check("deployment: live_fundraising_enabled is false",
              health.get("live_fundraising_enabled") is False and health.get("status") == "ok")

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ---- A. fresh desktop -------------------------------------------------
        errors_a: list[str] = []
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.on("console", lambda m: _console_filter(m, errors_a))
        page.on("pageerror", lambda e: errors_a.append(str(e)))
        page.goto(base + "/", wait_until="domcontentloaded", timeout=90000)
        _wait_workspace(page, rec, "fresh-desktop")
        _hero_checks(page, rec, "fresh-desktop")
        page.screenshot(path=str(shots / "1280-01-donor-hero.png"))
        page.locator("#needs-grid").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(shots / "1280-02-donor-cards.png"))
        _navigate_all_sections(page, rec, "fresh-desktop", shots, "1280")
        _create_animal_with_portrait(page, rec, "fresh-desktop", shots, "1280")
        _planner_complete_and_edit(page, rec, "fresh-desktop", shots, "1280")
        _planner_abstention_and_manual(page, rec, "fresh-desktop", shots, "1280")
        _operator_approve_gift_reconcile(page, rec, "fresh-desktop", shots, "1280")
        rec.check("fresh-desktop: no console/page errors", not errors_a, "; ".join(errors_a[:3]))
        state_file = Path(tempfile.mkdtemp()) / "state-desktop.json"
        ctx.storage_state(path=str(state_file))
        ctx.close()

        # ---- B. returning desktop ------------------------------------------
        errors_b: list[str] = []
        rctx = browser.new_context(viewport={"width": 1280, "height": 900}, storage_state=str(state_file))
        rpage = rctx.new_page()
        rpage.on("console", lambda m: _console_filter(m, errors_b))
        rpage.on("pageerror", lambda e: errors_b.append(str(e)))
        rpage.goto(base + "/", wait_until="domcontentloaded", timeout=90000)
        _wait_workspace(rpage, rec, "returning-desktop")
        _hero_checks(rpage, rec, "returning-desktop")
        _navigate_all_sections(rpage, rec, "returning-desktop")
        rpage.click("#tab-btn-rescuer")
        rpage.wait_for_timeout(300)
        rec.check("returning-desktop: planner panel present with currency-unit daily cost",
                  rpage.locator("#care-runway-panel").is_visible()
                  and rpage.input_value("#plan-daily-cost") == "25.00")
        rpage.wait_for_timeout(300)
        rpage.screenshot(path=str(shots / "1280-80-returning-context.png"))
        rec.check("returning-desktop: no console/page errors", not errors_b, "; ".join(errors_b[:3]))
        rctx.close()

        # ---- C. fresh mobile -----------------------------------------------
        errors_c: list[str] = []
        mctx = browser.new_context(viewport={"width": 390, "height": 844})
        mpage = mctx.new_page()
        mpage.on("console", lambda m: _console_filter(m, errors_c))
        mpage.on("pageerror", lambda e: errors_c.append(str(e)))
        mpage.goto(base + "/", wait_until="domcontentloaded", timeout=90000)
        _wait_workspace(mpage, rec, "fresh-mobile")
        _hero_checks(mpage, rec, "fresh-mobile")
        rec.check("fresh-mobile: no horizontal overflow on boot",
                  not mpage.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
        mpage.screenshot(path=str(shots / "390-01-donor-hero.png"))
        _create_animal_with_portrait(mpage, rec, "fresh-mobile", shots, "390")
        _planner_complete_and_edit(mpage, rec, "fresh-mobile", shots, "390")
        rec.check("fresh-mobile: no horizontal overflow after planner output",
                  not mpage.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
        mpage.screenshot(path=str(shots / "390-20-planner-mobile.png"), full_page=False)
        rec.check("fresh-mobile: no console/page errors", not errors_c, "; ".join(errors_c[:3]))
        mobile_state = Path(tempfile.mkdtemp()) / "state-mobile.json"
        mctx.storage_state(path=str(mobile_state))
        mctx.close()

        # ---- D. returning mobile -------------------------------------------
        errors_d: list[str] = []
        rmctx = browser.new_context(viewport={"width": 390, "height": 844}, storage_state=str(mobile_state))
        rmpage = rmctx.new_page()
        rmpage.on("console", lambda m: _console_filter(m, errors_d))
        rmpage.on("pageerror", lambda e: errors_d.append(str(e)))
        rmpage.goto(base + "/", wait_until="domcontentloaded", timeout=90000)
        _wait_workspace(rmpage, rec, "returning-mobile")
        _hero_checks(rmpage, rec, "returning-mobile")
        rec.check("returning-mobile: no horizontal overflow",
                  not rmpage.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
        rmpage.click("#tab-btn-rescuer")
        rmpage.wait_for_timeout(300)
        rec.check("returning-mobile: planner panel present", rmpage.locator("#care-runway-panel").is_visible())
        rmpage.screenshot(path=str(shots / "390-80-returning-mobile.png"))
        rec.check("returning-mobile: no console/page errors", not errors_d, "; ".join(errors_d[:3]))
        rmctx.close()
        browser.close()

    passed = sum(1 for c in rec.checks if c["passed"])
    total = len(rec.checks)
    evidence = {
        "phase": "6C",
        "schema": "pawdividend.production_browser_acceptance.v1",
        "base_url": base,
        "version": version,
        "health": health,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "browser": "chromium (playwright, real browser, public URL)",
        "console_error_filter": "Cloudflare edge-injected RUM beacon (static.cloudflareinsights.com) blocked by CSP script-src self; third-party, not application code",
        "contexts": ["fresh-desktop-1280", "returning-desktop-1280", "fresh-mobile-390", "returning-mobile-390"],
        "passed": passed,
        "total": total,
        "all_passed": passed == total,
        "duration_seconds": round(time.time() - started, 1),
        "checks": rec.checks,
        "screenshots": sorted(str(x.relative_to(ROOT)) for x in shots.glob("*.png")),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(evidence, indent=1) + "\n", encoding="utf-8")
    print(f"{passed}/{total} production browser checks passed -> {args.out}")
    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
