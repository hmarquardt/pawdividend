"""Phase 4.1 — real-browser acceptance against the PUBLIC PRODUCTION deployment.

Drives the deployed Cloudflare Worker through Chromium (no localhost, no mocked
APIs, no direct HTTP API calls) and verifies that the interactive workspace boots,
photographs load, all five sections navigate, simulated checkout produces a
receipt, the operator reconciles, and both a fresh and a returning browser
context work. Writes screenshots and a JSON evidence file.
"""

from __future__ import annotations

import argparse
import json
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "artifacts" / "public" / "phase4_1_production_browser_evidence.json"
DEFAULT_SHOTS = ROOT / "artifacts" / "public" / "phase4_production_screenshots"
TABS = ("donor", "sponsor", "rescuer", "operator", "research")


class Recorder:
    def __init__(self) -> None:
        self.checks: list[dict] = []

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.checks.append({"name": name, "passed": bool(ok), "detail": detail})
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".strip())
        return bool(ok)


def _wait_receipt(page, timeout: int = 20000) -> None:
    deadline = time.time() + timeout / 1000.0
    while time.time() < deadline:
        try:
            if len(page.locator("#receipt-output").inner_text().strip()) > 40:
                return
        except Exception:
            pass
        page.wait_for_timeout(250)
    raise TimeoutError("receipt did not render in time")


def _wait_workspace(page, rec: Recorder, ctx_name: str, timeout: int = 45000) -> None:
    page.wait_for_selector("#needs-grid .animal-card", timeout=timeout)
    cards = page.locator("#needs-grid .animal-card").count()
    rec.check(f"{ctx_name}: workspace initialized (animal cards rendered)", cards >= 8, f"cards={cards}")
    rec.check(f"{ctx_name}: no static-preview marker in served page",
              page.evaluate("!document.querySelector('meta[name=\"pawdividend-static-preview\"]')"))
    rec.check(f"{ctx_name}: static preview panel hidden",
              page.evaluate("(() => { const el = document.querySelector('#static-preview'); return !el || el.hidden || getComputedStyle(el).display === 'none'; })()"))


def _hero_checks(page, rec: Recorder, ctx_name: str) -> None:
    rec.check(f"{ctx_name}: hero heading visible",
              page.locator("#hero-heading").is_visible()
              and "Care, not popularity" in page.locator("#hero-heading").inner_text())
    hero = page.evaluate("(() => { const img = document.querySelector('#panel-donor img'); return img ? {complete: img.complete, w: img.naturalWidth, src: img.getAttribute('src')} : null; })()")
    rec.check(f"{ctx_name}: hero photograph rendered", bool(hero and hero["complete"] and hero["w"] >= 800), str(hero))
    page.evaluate("() => document.querySelector('#needs-grid .animal-card img').scrollIntoView({block: 'center'})")
    deadline = time.time() + 10
    portrait = None
    while time.time() < deadline:
        portrait = page.evaluate("(() => { const img = document.querySelector('#needs-grid .animal-card img'); return img ? {complete: img.complete, w: img.naturalWidth, src: img.getAttribute('src')} : null; })()")
        if portrait and portrait["complete"] and portrait["w"] >= 200:
            break
        page.wait_for_timeout(200)
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(200)
    rec.check(f"{ctx_name}: animal portrait photograph rendered",
              bool(portrait and portrait["complete"] and portrait["w"] >= 200), str(portrait))


def _navigate_all_sections(page, rec: Recorder, ctx_name: str, shots: Path | None = None) -> None:
    for key in TABS:
        page.click(f"#tab-btn-{key}")
        page.wait_for_timeout(250)
        visible = page.locator(f"#panel-{key}").is_visible()
        selected = page.get_attribute(f"#tab-btn-{key}", "aria-selected") == "true"
        rec.check(f"{ctx_name}: navigation -> {key}", visible and selected)
        if shots is not None and key in ("sponsor", "operator", "research"):
            num = {"sponsor": "03", "operator": "05", "research": "06"}[key]
            page.screenshot(path=str(shots / f"1280-{num}-{key}.png"))
    page.click("#tab-btn-donor")
    page.wait_for_timeout(200)


def _checkout(page, rec: Recorder, ctx_name: str, amount: str = "3.00") -> str:
    page.locator("#needs-grid .animal-card button").first.click()
    page.wait_for_selector("#donate-form", state="visible", timeout=15000)
    page.fill("#donate-amount", amount)
    page.evaluate("document.querySelector('#donate-amount').dispatchEvent(new Event('input', {bubbles: true}))")
    page.click("#btn-submit-donation")
    _wait_receipt(page)
    receipt = page.locator("#receipt-output").inner_text()
    rec.check(f"{ctx_name}: simulated checkout produced receipt",
              "SIMULATED" in receipt.upper() and "Personal Gift (Donor Receipt Total)" in receipt)
    rec.check(f"{ctx_name}: receipt does not claim an official tax receipt",
              "Official Tax Receipt" not in receipt)
    return receipt


def _operator(page, rec: Recorder, ctx_name: str) -> None:
    page.select_option("#role-select", "usr_operator_1")
    page.wait_for_timeout(600)
    page.click("#tab-btn-operator")
    page.wait_for_selector("#reconcile-summary .kpi-card", timeout=20000)
    summary = page.locator("#reconcile-summary").inner_text()
    rec.check(f"{ctx_name}: operator reconciliation PASS shown", "PASS" in summary.upper(), summary.replace("\n", " | ")[:160])
    rec.check(f"{ctx_name}: operator currency groups MYR + USD present", "MYR" in summary and "USD" in summary)
    page.select_option("#role-select", "usr_donor_1")
    page.wait_for_timeout(400)
    page.click("#tab-btn-donor")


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

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # ---- A. fresh desktop context ------------------------------------
        errors_a: list[str] = []
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.on("console", lambda m: errors_a.append(m.text) if m.type == "error" and "static.cloudflareinsights.com" not in m.text else None)
        page.on("pageerror", lambda e: errors_a.append(str(e)))
        page.goto(base + "/", wait_until="domcontentloaded", timeout=60000)
        _wait_workspace(page, rec, "fresh-desktop")
        _hero_checks(page, rec, "fresh-desktop")
        page.screenshot(path=str(shots / "1280-01-donor-hero.png"))
        page.locator("#needs-grid").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(shots / "1280-02-donor-cards.png"))
        _navigate_all_sections(page, rec, "fresh-desktop", shots)
        _checkout(page, rec, "fresh-desktop")
        page.screenshot(path=str(shots / "1280-70-receipt.png"))
        _operator(page, rec, "fresh-desktop")
        page.screenshot(path=str(shots / "1280-05-operator.png"), full_page=True)
        rec.check("fresh-desktop: no console/page errors", not errors_a, "; ".join(errors_a[:3]))
        state_file = Path(tempfile.mkdtemp()) / "state.json"
        ctx.storage_state(path=str(state_file))
        ctx.close()

        # ---- B. returning browser context (same cookies/storage) ---------
        errors_b: list[str] = []
        rctx = browser.new_context(viewport={"width": 1280, "height": 900}, storage_state=str(state_file))
        rpage = rctx.new_page()
        rpage.on("console", lambda m: errors_b.append(m.text) if m.type == "error" and "static.cloudflareinsights.com" not in m.text else None)
        rpage.on("pageerror", lambda e: errors_b.append(str(e)))
        rpage.goto(base + "/", wait_until="domcontentloaded", timeout=60000)
        _wait_workspace(rpage, rec, "returning-desktop")
        _hero_checks(rpage, rec, "returning-desktop")
        _navigate_all_sections(rpage, rec, "returning-desktop")
        rpage.wait_for_timeout(600)
        rpage.screenshot(path=str(shots / "1280-80-returning-context.png"))
        rec.check("returning-desktop: no console/page errors", not errors_b, "; ".join(errors_b[:3]))
        rctx.close()

        # ---- C. fresh mobile context -------------------------------------
        errors_c: list[str] = []
        mctx = browser.new_context(viewport={"width": 390, "height": 844})
        mpage = mctx.new_page()
        mpage.on("console", lambda m: errors_c.append(m.text) if m.type == "error" and "static.cloudflareinsights.com" not in m.text else None)
        mpage.on("pageerror", lambda e: errors_c.append(str(e)))
        mpage.goto(base + "/", wait_until="domcontentloaded", timeout=60000)
        _wait_workspace(mpage, rec, "fresh-mobile")
        _hero_checks(mpage, rec, "fresh-mobile")
        rec.check("fresh-mobile: no horizontal overflow",
                  not mpage.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))
        mpage.screenshot(path=str(shots / "390-01-donor-hero.png"))
        button = mpage.locator("#needs-grid .animal-card button").first
        button.scroll_into_view_if_needed()
        mpage.wait_for_timeout(300)
        button.click()
        mpage.wait_for_selector("#donate-form", state="visible", timeout=15000)
        mpage.wait_for_timeout(500)
        rec.check("fresh-mobile: inline checkout visible after card action", mpage.locator("#donate-form").is_visible())
        mpage.screenshot(path=str(shots / "390-11-mobile-inline-checkout.png"))
        mpage.fill("#donate-amount", "3.00")
        mpage.click("#btn-submit-donation")
        _wait_receipt(mpage)
        rec.check("fresh-mobile: simulated checkout produced receipt",
                  "Personal Gift (Donor Receipt Total)" in mpage.locator("#receipt-output").inner_text())
        mpage.screenshot(path=str(shots / "390-12-mobile-receipt.png"))
        rec.check("fresh-mobile: no console/page errors", not errors_c, "; ".join(errors_c[:3]))
        mctx.close()

        browser.close()

    passed = sum(1 for c in rec.checks if c["passed"])
    total = len(rec.checks)
    evidence = {
        "phase": "4.1",
        "schema": "pawdividend.production_browser_acceptance.v1",
        "base_url": base,
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "browser": "chromium (playwright, real browser, public URL)",
        "console_error_filter": "Cloudflare edge-injected RUM beacon (static.cloudflareinsights.com) blocked by CSP script-src self; third-party, not application code",
        "contexts": ["fresh-desktop-1280", "returning-desktop-1280", "fresh-mobile-390"],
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
