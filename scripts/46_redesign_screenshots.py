"""Phase 4: capture redesign screenshots at 390 / 768 / 1280 / 1920 and audit layout."""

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

OUT = Path("artifacts/public/phase4_screenshots")
AUDIT = Path("artifacts/public/phase4_redesign_audit.json")
WIDTHS = {320: 720, 390: 844, 768: 1024, 1280: 900, 1920: 1080}


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    port = free_port()
    base = f"http://127.0.0.1:{port}"
    audit: dict = {"generated_at": datetime.now(timezone.utc).isoformat(), "widths": {}, "console_errors": []}
    with tempfile.TemporaryDirectory() as tmp:
        app = create_app(Path(tmp) / "redesign.db")
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        time.sleep(1.5)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            # One session (admission cap is 3 per client): resize one page across widths.
            context = browser.new_context(viewport={"width": 390, "height": 844})
            page = context.new_page()
            page.on("console", lambda m: audit["console_errors"].append(m.text) if m.type == "error" else None)
            page.goto(base, wait_until="networkidle")
            page.wait_for_selector(".animal-card")
            for width, height in WIDTHS.items():
                page.set_viewport_size({"width": width, "height": height})
                page.wait_for_timeout(250)
                page.click("#tab-btn-donor")
                page.wait_for_timeout(250)
                page.screenshot(path=str(OUT / f"{width}-01-donor-hero.png"))
                page.screenshot(path=str(OUT / f"{width}-02-donor-full.png"), full_page=True)
                for index, tab in enumerate(("sponsor", "rescuer", "operator", "research"), start=3):
                    page.click(f"#tab-btn-{tab}")
                    page.wait_for_timeout(600)
                    page.screenshot(path=str(OUT / f"{width}-0{index}-{tab}.png"), full_page=True)
                if width == 390:
                    page.click("#tab-btn-donor")
                    page.wait_for_timeout(300)
                    page.locator(".animal-card button").first.click()
                    page.wait_for_timeout(600)
                    page.screenshot(path=str(OUT / "390-11-mobile-inline-checkout.png"))
                metrics = page.evaluate(
                    """() => ({ overflow: document.documentElement.scrollWidth > window.innerWidth,
                        scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
                        smallTargets: Array.from(document.querySelectorAll('button, select, input, a.btn'))
                          .filter(n => n.offsetParent !== null)
                          .filter(n => { const r = n.getBoundingClientRect(); return r.height > 0 && r.height < 40; })
                          .map(n => (n.id || n.className || n.tagName) + ':' + Math.round(n.getBoundingClientRect().height)) }) """
                )
                audit["widths"][str(width)] = metrics
            context.close()
            # Loading state
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            page.add_init_script("const f=window.fetch; window.fetch=(u,o)=>String(u).includes('/api/session')?new Promise(r=>setTimeout(()=>r(f(u,o)),2500)):f(u,o);")
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_selector("#workspace-state-loading:not([hidden])")
            page.screenshot(path=str(OUT / "1280-09-loading-state.png"))
            context.close()
            # Error state
            context = browser.new_context(viewport={"width": 1280, "height": 900})
            page = context.new_page()
            page.add_init_script("const f=window.fetch; window.fetch=(u,o)=>String(u).includes('/api/session')?Promise.reject(new Error('network unavailable')):f(u,o);")
            page.goto(base, wait_until="domcontentloaded")
            page.wait_for_selector("#workspace-error:not([hidden])")
            page.wait_for_timeout(300)
            page.screenshot(path=str(OUT / "1280-10-error-state.png"))
            context.close()
            browser.close()
        server.should_exit = True
        thread.join(timeout=5)
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT.write_text(json.dumps(audit, indent=1))
    print(json.dumps({k: {"overflow": v["overflow"], "smallTargets": len(v["smallTargets"]), "examples": v["smallTargets"][:5]} for k, v in audit["widths"].items()}, indent=1))
    print("console errors:", len(audit["console_errors"]), audit["console_errors"][:2])


if __name__ == "__main__":
    main()
