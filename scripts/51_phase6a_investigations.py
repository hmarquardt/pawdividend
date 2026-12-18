#!/usr/bin/env python3
"""Phase 6A investigations: advisory label inversion and HTTP 400 portrait selection."""
from __future__ import annotations
import json, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pawdividend.advisory import AdoptionOutcomeComparator  # noqa: E402
from pawdividend import app as app_module  # noqa: E402
from pawdividend.config import AUSTIN_ADVISORY_MODEL_PATH, DEMO_IMAGES_DIR  # noqa: E402

OUT = ROOT / "artifacts" / "public" / "phase6a_investigations.json"


def main() -> int:
    artifact = json.loads(AUSTIN_ADVISORY_MODEL_PATH.read_text())
    comparator = AdoptionOutcomeComparator()
    examples = []
    for label, species, age in [("Dog, 30 months (Harimau-like)", "Dog", 30.0), ("Dog, 24 months", "Dog", 24.0), ("Cat, 8 months", "Cat", 8.0), ("Cat, 54 months", "Cat", 54.0)]:
        r = comparator.score(species=species, age_months=age, is_mixed_breed=True, is_stray_intake=False)
        p_non = float(r["comparator_probability"])
        examples.append({
            "profile": label, "comparator_probability": p_non,
            "meaning_per_artifact": "P(no recorded adoption within 30 days | Austin shelter)",
            "ui_currently_displays_pct_adopted": int(round(p_non * 100)),
            "correct_adoption_probability_pct": round((1 - p_non) * 100, 1),
            "absolute_error_pp": round(abs((1 - p_non) * 100 - p_non * 100), 1),
            "band_label": r["band_label"], "band": r["band"],
        })
    app_js = (ROOT / "src" / "pawdividend" / "static" / "app.js").read_text()
    lines = app_js.splitlines()
    ui_line = next((i + 1 for i, l in enumerate(lines) if "% adopted within 30 days" in l), None)
    ui_excerpt = lines[ui_line - 1].strip() if ui_line else ""
    pct_line = ui_line - 1 if ui_line and ui_line >= 2 else None
    pct_expression = lines[pct_line - 1].strip() if pct_line else ""
    uses_raw = ("comparator_probability" in pct_expression and "1 -" not in pct_expression and "1-" not in pct_expression)

    # Portrait validation path
    deploy = ROOT / "deploy" / "cloudflare" / "pawdividend"
    dist_demo = ROOT / "dist" / "static" / "demo_images"
    probe = json.loads((ROOT / "artifacts" / "public" / "phase6a_live_portrait_probe.json").read_text())
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "6A",
        "label_inversion": {
            "artifact_objective": artifact.get("objective"),
            "artifact_label_definition": artifact.get("label_definition"),
            "artifact_bands": artifact.get("bands"),
            "finding": "comparator_probability is P(no recorded adoption <= 30 days); the intake UI prints it directly as 'about X% adopted within 30 days'.",
            "ui_source_file": "src/pawdividend/static/app.js",
            "ui_line": ui_line,
            "pct_expression_line": pct_line,
            "pct_expression": pct_expression,
            "ui_excerpt": ui_excerpt,
            "ui_uses_raw_probability_for_adopted_label": uses_raw,
            "examples": examples,
            "band_label_note": "Bands are based on non-adoption probability: 'lower' means lower non-adoption (more likely adopted), 'higher' means higher non-adoption. The UI's 'Lower than typical — about X% adopted' phrasing is also ambiguous relative to the band direction.",
            "recommended_fix": "Display comparator_probability as 'no recorded adoption within 30 days' or display (1 - comparator_probability) as 'adopted within 30 days', and align the band label wording; add a regression test; no production change made in Phase 6A.",
            "severity": "User-facing misinterpretation of the only deployed AI score; not a money/ledger defect (advisory never sets eligibility/priority/funding).",
        },
        "portrait_http_400": {
            "observed": probe,
            "local": {
                "allowed_images_count": len(app_module.ALLOWED_IMAGES),
                "allowed_images_sample": sorted(app_module.ALLOWED_IMAGES)[:5],
                "demo_images_dir": str(DEMO_IMAGES_DIR),
                "demo_images_dir_exists": DEMO_IMAGES_DIR.exists(),
                "staged_worker_package_demo_images_exists": (deploy / "static" / "demo_images").exists(),
                "dist_static_demo_images_exists": dist_demo.exists(),
                "dist_static_demo_images_count": len(list(dist_demo.glob("pet_*.png"))) if dist_demo.exists() else 0,
            },
            "root_cause": "app.py builds ALLOWED_IMAGES with DEMO_IMAGES_DIR.glob('pet_*.png') at import time. The Cloudflare Worker serves static assets from the ASSETS binding (dist/) rather than the Python filesystem; the staging script copies *.py only (and generates advisory_artifact.py for the model JSON) but does not bundle a demo-image allowlist. In the Worker, the directory does not exist, ALLOWED_IMAGES is empty, so any non-null image_filename returns HTTP 400 'Select a bundled synthetic portrait.' The no-photo path (null) succeeds.",
            "evidence": {
                "app_allowlist_source": "src/pawdividend/app.py lines 149-152",
                "config_demo_dir_source": "src/pawdividend/config.py lines 11-13",
                "worker_assets_binding": "deploy/cloudflare/wrangler.jsonc assets.directory ../../dist",
                "staging_script": "scripts/41_stage_cloudflare_worker.py copies *.py and generates advisory_artifact.py only",
                "live_probe": "3 bundled filenames -> HTTP 400; no-photo -> HTTP 200",
            },
            "impact": "Creating a profile with a bundled portrait fails on the deployed worker; no-photo profiles work. Video capture used the genuine no-photo path. Not a funds/ledger issue.",
            "recommended_fix": "Use a static, bundled filename allowlist (or bundle a manifest with the Worker) instead of filesystem glob; add worker-runtime regression test; no production change made in Phase 6A.",
        },
        "production_changed": False,
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print("wrote", OUT)
    print("label inversion confirmed:", uses_raw, "| examples:", [(e["profile"], e["ui_currently_displays_pct_adopted"], e["correct_adoption_probability_pct"]) for e in examples])
    print("local allowed images:", len(app_module.ALLOWED_IMAGES), "| staged worker demo_images exists:", (deploy / "static" / "demo_images").exists())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
