"""Browser automation E2E test validating mobile/desktop layouts, keyboard nav & workflows."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from aifurgood.config import PROJECT_ROOT


def test_playwright_mobile_and_desktop_journeys() -> None:
    script_path = PROJECT_ROOT / "scripts" / "19_run_playwright_e2e_and_screenshots.py"
    spec = importlib.util.spec_from_file_location("pw_e2e", script_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    summary = mod.run_playwright_e2e(capture_screenshots=False)
    assert summary["mobile_metrics"]["overflow"] is False
    assert summary["mobile_metrics"]["minTap"] >= 43.0
    assert summary["console_errors"] == []
    assert summary["page_errors"] == []
