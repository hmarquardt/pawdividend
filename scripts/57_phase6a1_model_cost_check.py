#!/usr/bin/env python3
"""Phase 6A.1 — assess model artifact size, inference cost and public notebook reproducibility."""
from __future__ import annotations
import json, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import importlib.util
spec = importlib.util.spec_from_file_location("ms", ROOT / "scripts" / "54_phase6a1_multi_shelter_validation.py")
ms = importlib.util.module_from_spec(spec); spec.loader.exec_module(ms)

IN = ROOT / "data" / "derived" / "phase6a1_harmonized_episodes.parquet"
OUT = ROOT / "artifacts" / "public" / "phase6a1_model_cost_check.json"


def main() -> int:
    t0 = time.time()
    df = pd.read_parquet(IN)
    fit = df[df["period"] == "fit"].copy()
    X, y, sw = ms.build_training_arrays(fit, include_site=False, equal_shelter_weights=True)
    model = ms.fit_model(X, y, sw)
    del X, y
    # serialised tree payload size (what a pure-Python production export would carry)
    dump = model.booster_.dump_model()
    dump_json = json.dumps(dump)
    # sample profiles for latency (2,000 eval profiles, 12-week scoring per profile)
    sample = df[df["period"] == "eval"].sample(2000, random_state=42)
    t1 = time.time()
    probs = ms.predict_probs_weeks(model, sample, include_site=False)
    dt = time.time() - t1
    ms_per_profile = 1000.0 * dt / len(sample)
    report = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": "Indicative local LightGBM scoring benchmark; production pure-Python scoring will be slower than LightGBM. No paid API; classical model; artifact size estimate from serialized trees.",
        "model": "pooled multi-shelter weekly competing-risks LightGBM (100 trees, 5 classes)",
        "n_trees_total": int(getattr(model.booster_, "num_trees", lambda: None)()),
        "serialized_tree_json_bytes": len(dump_json.encode("utf-8")),
        "serialized_tree_json_mb": round(len(dump_json.encode("utf-8")) / 1e6, 2),
        "inference_2000_profiles_12_weeks_seconds": round(dt, 3),
        "inference_ms_per_profile_lightgbm": round(ms_per_profile, 3),
        "inference_profiles_per_second": round(len(sample) / dt, 1),
        "comparison": {"advisory_comparator_artifact_bytes": 266934, "advisory_comparator_ms_p50": 0.038},
        "deployment_notes": [
            "No paid runtime API and no GPU required; classical tree model.",
            "Serialized multiclass tree payload is substantially larger than the advisory comparator; export optimisation (fewer trees / merged classes / pruning) or compressed JSON should be evaluated in Phase 6B before bundling.",
            "Main product cost is hosting the FastAPI + SQLite/DO workspace, not inference; Phase 6A estimated ~$1.26/mo compute at 1k MAU.",
        ],
        "public_notebook_reproducibility": {
            "raw_data_in_public_repo": False,
            "redistributable_sources": ["Austin Animal Center (public domain)", "Long Beach (CC BY 4.0, attribution)", "Louisville (PDDL)"],
            "sources_without_explicit_redistribution_licence": ["Sonoma (Terms of Use; license unset)", "Dallas (no license field; Open Data Policy)"],
            "notebook_reproducibility_plan": "Notebook downloads/attaches the public source CSVs directly from official portals (checksums in SOURCE.json) or uses local paths; no raw data or restricted records committed; harmonization and validation scripts are deterministic with fixed seeds; no PetFinder.my restricted data or weights in the notebook/model artifact.",
            "runtime": "Acquisition ~1–2 min; harmonization ~1 min (Austin episode construction dominates); pooled validation ~2–3 min locally; LightGBM on CPU, internet only for source downloads.",
        },
        "runtime_seconds": round(time.time() - t0, 1),
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ["n_trees_total", "serialized_tree_json_mb", "inference_ms_per_profile_lightgbm", "inference_profiles_per_second", "runtime_seconds"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
