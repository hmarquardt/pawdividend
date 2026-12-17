"""Phase 0B integrity, leakage, ledger invariant, and compliance verification tests."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from aifurgood.causal_fundraising import (
    POST_TREATMENT_EXCLUDED,
    SENSITIVE_EXCLUDED,
    get_safe_karlan_features,
)
from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PRIVATE_DIR,
    ARTIFACTS_PUBLIC_DIR,
    EXTERNAL_DATA_DIR,
    NOTEBOOKS_DIR,
    PAWPULARITY_DIR,
    PROJECT_ROOT,
    REPORTS_DIR,
    RESEARCH_DIR,
)
from aifurgood.governance import load_json, scan_text_for_restricted_leaks, validate_experiment_record

EXPECTED_EXPERIMENTS = [
    "EXP-001",
    "EXP-002",
    "EXP-003",
    "EXP-004",
    "EXP-005",
    "EXP-006",
    "EXP-007",
    "EXP-007-linkage",
    "EXP-008",
    "EXP-009",
    "EXP-010",
    "EXP-011",
    "EXP-012",
]


def test_all_experiment_records_valid_against_schema() -> None:
    schema_path = RESEARCH_DIR / "experiment-result-schema.json"
    exp_dir = ARTIFACTS_PUBLIC_DIR / "experiments"
    for exp_id in EXPECTED_EXPERIMENTS:
        p = exp_dir / f"{exp_id}.json"
        assert p.exists(), f"Missing experiment record: {p}"
        rec = load_json(p)
        errs = validate_experiment_record(rec, schema_path=schema_path)
        assert errs == [], f"Schema errors for {exp_id}: {errs}"
        assert rec["leakage_checks_passed"] is True


def test_split_manifests_enforce_strict_isolation() -> None:
    ad_splits = pd.read_parquet(ARTIFACTS_PRIVATE_DIR / "splits" / "adoption_splits.parquet")
    dev_mask = ~ad_splits["is_holdout"]
    hold_mask = ad_splits["is_holdout"]
    assert len(set(ad_splits.loc[dev_mask, "RescuerID"]) & set(ad_splits.loc[hold_mask, "RescuerID"])) == 0
    assert len(set(ad_splits.loc[dev_mask, "adoption_group_id"]) & set(ad_splits.loc[hold_mask, "adoption_group_id"])) == 0
    for i in range(5):
        for j in range(i + 1, 5):
            gi = set(ad_splits.loc[ad_splits["fold"] == i, "adoption_group_id"])
            gj = set(ad_splits.loc[ad_splits["fold"] == j, "adoption_group_id"])
            assert len(gi & gj) == 0

    paw_splits = pd.read_parquet(ARTIFACTS_PRIVATE_DIR / "splits" / "pawpularity_splits.parquet")
    excl = paw_splits["transfer_excluded"]
    assert not bool((excl & (paw_splits["transfer_fold"] >= 0)).any())
    assert not bool((excl & paw_splits["transfer_is_holdout"]).any())
    std_dev_clusters = set(paw_splits.loc[~paw_splits["std_is_holdout"], "paw_cluster_id"])
    std_hold_clusters = set(paw_splits.loc[paw_splits["std_is_holdout"], "paw_cluster_id"])
    assert len(std_dev_clusters & std_hold_clusters) == 0


def test_causal_feature_guard_excludes_post_treatment_and_sensitive() -> None:
    df = pd.read_stata(
        EXTERNAL_DATA_DIR / "karlan_list_2007" / "AER merged.dta", convert_categoricals=False
    )
    safe_df = get_safe_karlan_features(df.head(50))
    for col in POST_TREATMENT_EXCLUDED + SENSITIVE_EXCLUDED:
        assert col not in safe_df.columns


def test_allocation_concurrency_invariants_zero_overspend() -> None:
    sim = load_json(ARTIFACTS_PUBLIC_DIR / "allocation_sim.json")
    stress = sim["exp011_concurrency_stress"]
    assert stress["overspend_cents"] == 0
    assert stress["duplicate_credits"] == 0
    assert stress["invariant_conserved"] is True
    for rows in sim["budget_scenarios"].values():
        for r in rows:
            assert r["overspend_cents"] == 0
            assert r["invariant_conserved"] is True


def test_phase0b_publishable_files_have_no_leaks_or_tracked_restricted_artifacts() -> None:
    ad_train = pd.read_csv(ADOPTION_DIR / "train" / "train.csv", usecols=["PetID", "RescuerID"])
    pw_train = pd.read_csv(PAWPULARITY_DIR / "train.csv", usecols=["Id"])
    rng = np.random.default_rng(42)
    forbidden = set(rng.choice(ad_train["PetID"].astype(str).to_numpy(), size=400, replace=False))
    forbidden.update(rng.choice(ad_train["RescuerID"].astype(str).to_numpy(), size=300, replace=False))
    forbidden.update(rng.choice(pw_train["Id"].astype(str).to_numpy(), size=300, replace=False))

    for d in (REPORTS_DIR, RESEARCH_DIR, ARTIFACTS_PUBLIC_DIR, NOTEBOOKS_DIR):
        for p in sorted(d.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in {".md", ".json", ".ipynb", ".txt"}:
                continue
            if p.suffix.lower() == ".ipynb":
                nb = json.loads(p.read_text(encoding="utf-8"))
                parts = []
                for cell in nb.get("cells", []):
                    parts.extend(cell.get("source", []))
                    for out in cell.get("outputs", []):
                        parts.extend(out.get("text", []))
                text = "\n".join(parts)
            else:
                text = p.read_text(encoding="utf-8")
            assert scan_text_for_restricted_leaks(text, forbidden_ids=forbidden) == [], f"Leak in {p}"

    # Verify private binary artifacts are gitignored
    priv_samples = [
        "artifacts/private/splits/adoption_splits.parquet",
        "artifacts/private/embeddings/paw_train_convnext.npy",
        "artifacts/private/models/mobilenet_v3_large_emb.onnx",
        "artifacts/private/cross_dataset_linkage_manifest.parquet",
    ]
    res = subprocess.run(
        ["git", "-C", str(PROJECT_ROOT), "check-ignore", "-v", *priv_samples],
        capture_output=True,
        text=True,
        check=True,
    )
    assert len([ln for ln in res.stdout.splitlines() if ln.strip()]) == len(priv_samples)
