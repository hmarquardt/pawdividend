"""Benchmark the exact advisory artifact proposed for deployment.

Scores the frozen 2021-2022 evaluation cohorts with the shipped pure-Python scorer
(no LightGBM import) and reports AUROC/Brier, parity against the research run, local
latency and artifact size. The evaluation cohorts are read-only; nothing here tunes
the artifact.
"""

from __future__ import annotations

import importlib.util
import json
import statistics
import time
from pathlib import Path

import pandas as pd

from aifurgood.config import ARTIFACTS_PUBLIC_DIR, EXTERNAL_DATA_DIR, PROJECT_ROOT
from aifurgood.governance import save_json, sha256_file, utc_now_iso
from pawdividend.advisory import AdoptionOutcomeComparator, comparator_features
from pawdividend.config import AUSTIN_ADVISORY_MODEL_PATH


def _load_protocol():
    spec = importlib.util.spec_from_file_location(
        "austin_protocol_bench", PROJECT_ROOT / "scripts" / "21_revalidate_austin.py"
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    study = _load_protocol()
    comparator = AdoptionOutcomeComparator(AUSTIN_ADVISORY_MODEL_PATH)
    if not comparator.available:
        raise SystemExit("advisory artifact unavailable")

    source = EXTERNAL_DATA_DIR / "austin_animal_center"
    intakes, outcomes = (
        pd.read_csv(source / f"aac_{part}_2013_2025.csv", low_memory=False)
        for part in ("intakes", "outcomes")
    )
    frame = study.episodes(intakes, outcomes)
    frame = frame[frame["animal_type"].isin(["Cat", "Dog"])]
    prior = set(frame.loc[frame["event_time"] < study.FINAL_START, "animal_id"])
    forward = frame[(frame["event_time"] >= study.FINAL_START) & (frame["deadline"] < study.ARCHIVAL_START)]
    unseen = forward[~forward["animal_id"].isin(prior)]

    tracks = {}
    for name, population in (("temporal", forward), ("unseen", unseen)):
        scored = population[population["known"]].reset_index(drop=True)
        features = study.features(scored)
        rows = features.to_numpy(dtype=float)
        probabilities = []
        latencies_ms = []
        for row in rows:
            start = time.perf_counter()
            probability = comparator.score(
                species="Cat" if row[0] == 1.0 else "Dog",
                age_months=float(max(0.0, (2.718281828459045 ** row[1]) - 1.0)),
                is_mixed_breed=bool(row[5]),
                is_stray_intake=bool(row[7]),
            )["comparator_probability"]
            latencies_ms.append((time.perf_counter() - start) * 1000)
            probabilities.append(probability)
        import numpy as np

        metrics = study.metrics(scored, np.asarray(probabilities))
        latencies_ms.sort()
        tracks[name] = {
            "episodes": int(len(population)),
            "scored_episodes": int(len(scored)),
            "auroc": round(float(metrics["auroc"]), 4),
            "brier": round(float(metrics["brier"]), 4),
            "average_precision": round(float(metrics["average_precision"]), 4),
            "auroc_cluster_ci95": [round(float(x), 4) for x in metrics["auroc_cluster_ci95"]],
            "brier_cluster_ci95": [round(float(x), 4) for x in metrics["brier_cluster_ci95"]],
            "latency_ms_p50": round(statistics.median(latencies_ms), 4),
            "latency_ms_p95": round(latencies_ms[int(len(latencies_ms) * 0.95)], 4),
        }

    research = ARTIFACTS_PUBLIC_DIR / "phase2b_austin_revalidation_v2.json"
    reference = json.loads(research.read_text())["tracks"] if research.exists() else {}
    payload = {
        "evidence_type": "derived",
        "generated_utc": utc_now_iso(),
        "artifact_path": str(AUSTIN_ADVISORY_MODEL_PATH.relative_to(PROJECT_ROOT)),
        "artifact_sha256": sha256_file(AUSTIN_ADVISORY_MODEL_PATH),
        "artifact_bytes": AUSTIN_ADVISORY_MODEL_PATH.stat().st_size,
        "artifact_id": json.loads(AUSTIN_ADVISORY_MODEL_PATH.read_text())["artifact_id"],
        "runtime": "pure-Python tree scorer (no LightGBM, no ONNX Runtime)",
        "scorer_parity": json.loads(AUSTIN_ADVISORY_MODEL_PATH.read_text())["scorer_parity"],
        "tracks": tracks,
        "comparison_with_research_run": {
            track: {
                "research_lightgbm_auroc": reference.get(track, {}).get("models", {})
                    .get("lightgbm_platt", {}).get("auroc"),
                "shipped_artifact_auroc": tracks[track]["auroc"],
                "research_lightgbm_brier": reference.get(track, {}).get("models", {})
                    .get("lightgbm_platt", {}).get("brier"),
                "shipped_artifact_brier": tracks[track]["brier"],
            }
            for track in tracks
        },
    }
    save_json(ARTIFACTS_PUBLIC_DIR / "phase2c_advisory_model_benchmark.json", payload)
    for track, values in tracks.items():
        print(track, values["scored_episodes"], values["auroc"], values["brier"],
              "p50_ms", values["latency_ms_p50"], "p95_ms", values["latency_ms_p95"])
    print("artifact bytes", payload["artifact_bytes"], "sha256", payload["artifact_sha256"][:16])


if __name__ == "__main__":
    main()
