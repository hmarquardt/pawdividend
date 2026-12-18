#!/usr/bin/env python3
"""Phase 6D — validate the executed competition notebook and record reproduced evidence."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "pawdividend_competition_notebook.ipynb"
OUT = ROOT / "artifacts" / "public" / "phase6d_notebook_execution.json"


def main() -> int:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    errors, figure_count, texts = [], 0, []
    for index, cell in enumerate(notebook["cells"]):
        if cell["cell_type"] != "code":
            continue
        for output in cell.get("outputs", []):
            if output.get("output_type") == "error":
                errors.append({"cell": index, "ename": output.get("ename"), "evalue": output.get("evalue")})
            if "image/png" in (output.get("data") or {}):
                figure_count += 1
            text = output.get("text") or (output.get("data") or {}).get("text/plain") or ""
            if isinstance(text, list):
                text = "".join(text)
            texts.append(str(text))
    blob = "\n".join(texts)

    def search(pattern: str, default=None):
        match = re.search(pattern, blob, re.MULTILINE)
        return match.group(1) if match else default

    environment = {}
    for name in ("python", "platform", "numpy", "pandas", "scikit-learn", "lightgbm", "matplotlib", "seed"):
        value = search(rf"^{re.escape(name)}\s+(.+)$", None) if name != "python" else search(r"^python\s+(.+)$")
        environment[name] = value.strip() if value else None

    reproduced = {
        "adoption_brier_84": search(r"adoption Brier 84d = ([0-9.]+)"),
        "adoption_auroc_84": search(r"adoption AUROC 84d = ([0-9.]+)"),
        "duration_mae_days": search(r"duration MAE \(days\) = ([0-9.]+)"),
        "max_metric_discrepancy_vs_recorded_phase6b": search(r"max absolute discrepancy between reproduced and recorded Phase 6B metrics: ([0-9.eE+-]+)"),
        "pure_python_vs_lightgbm_max_abs_probability_difference": search(r"pure-Python vs LightGBM max abs probability difference: ([0-9.eE+-]+)"),
        "retrained_vs_deployed_artifact_max_abs_probability_difference": search(r"retrained compact model vs deployed Phase 6C artifact max abs probability difference: ([0-9.eE+-]+)"),
        "pure_python_ms_per_profile": search(r"pure-Python scoring: ([0-9.]+) ms per profile"),
        "training_seconds": search(r"training seconds: ([0-9.]+)"),
        "missingness_rule_accuracy": search(r"simple missingness rule accuracy: ([0-9.]+)"),
        "planner_agreement": search(r"retrained vs deployed planner decisions agree on ([0-9/]+) representative profiles"),
        "wall_clock_seconds": search(r"Notebook wall-clock seconds: ([0-9.]+)"),
        "peak_process_rss_mb": search(r"Peak process RSS \(MB\): ([0-9.]+)"),
    }
    notebook_text = json.dumps(notebook)
    checks = {
        "zero_cell_errors": len(errors) == 0,
        "figures_rendered": figure_count >= 8,
        "reproduced_metrics_match_deployed": reproduced["max_metric_discrepancy_vs_recorded_phase6b"] == "0.0",
        "compact_parity_within_1e-6": float(reproduced["pure_python_vs_lightgbm_max_abs_probability_difference"] or 1.0) < 1e-6,
        "retrained_equals_deployed_artifact": reproduced["retrained_vs_deployed_artifact_max_abs_probability_difference"] == "0.0",
        "no_local_absolute_paths": "/Users/hmarquardt" not in notebook_text and "/tmp/" not in notebook_text,
        "no_credentials": all(token not in notebook_text for token in ("kaggle.json", "KAGGLE_API_TOKEN", "api_token")),
        "sections_present": all(section in notebook_text for section in (
            "## 1. The fundraising problem", "## 2. PetFinder.my dataset exploration",
            "## 3. Donor-matching experiments", "## 4. External shelter data",
            "## 5. Care Runway release model: training", "## 6. Chronological validation",
            "## 7. External-domain performance", "## 8. Compact export",
            "## 9. Fundraising-target calculation", "## 10. What the model does not decide",
            "## 11. Limitations", "## Appendix")),
    }
    report = {
        "phase": "6D",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "notebook": "notebooks/pawdividend_competition_notebook.ipynb",
        "notebook_sha256": hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest(),
        "execution_context": "local clean kernel (nbconvert --execute) against the staged Kaggle dataset snapshot v1.0.0; Kaggle-hosted execution is the definitive run and requires owner authorization",
        "cells": len(notebook["cells"]),
        "code_cells": sum(1 for cell in notebook["cells"] if cell["cell_type"] == "code"),
        "markdown_cells": sum(1 for cell in notebook["cells"] if cell["cell_type"] == "markdown"),
        "figure_outputs": figure_count,
        "cell_errors": errors,
        "environment": environment,
        "reproduced": reproduced,
        "checks": checks,
        "checks_passed": sum(1 for ok in checks.values() if ok),
        "checks_total": len(checks),
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{report['checks_passed']}/{report['checks_total']} notebook evidence checks passed -> {OUT}")
    print(json.dumps({k: reproduced[k] for k in ("adoption_brier_84", "adoption_auroc_84", "duration_mae_days", "wall_clock_seconds", "peak_process_rss_mb")}, indent=1))
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
