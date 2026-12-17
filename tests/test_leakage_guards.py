"""Tests verifying CV grouping guards, pre-outcome feature filters, and zero raw data leaks."""

from __future__ import annotations

import json
import numpy as np
import pandas as pd

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PUBLIC_DIR,
    GLOBAL_SEED,
    NOTEBOOKS_DIR,
    PAWPULARITY_DIR,
    REPORTS_DIR,
    RESEARCH_DIR,
)
from aifurgood.eda_adoption import get_safe_pre_outcome_features, make_adoption_cv_splits
from aifurgood.eda_pawpularity import make_pawpularity_cv_splits
from aifurgood.governance import load_json, scan_text_for_restricted_leaks


def test_adoption_cv_has_zero_rescuer_overlap() -> None:
    df = pd.read_csv(ADOPTION_DIR / "train" / "train.csv", usecols=["PetID", "RescuerID", "AdoptionSpeed"])
    folds = make_adoption_cv_splits(df, n_splits=5, seed=GLOBAL_SEED)
    assert len(folds) == len(df)
    assert set(folds.tolist()) == {0, 1, 2, 3, 4}

    fold_rescuers = [set(df.loc[folds == k, "RescuerID"].astype(str)) for k in range(5)]
    for i in range(5):
        for j in range(i + 1, 5):
            assert len(fold_rescuers[i] & fold_rescuers[j]) == 0


def test_pawpularity_cv_has_zero_cluster_overlap() -> None:
    df = pd.read_csv(PAWPULARITY_DIR / "train.csv", usecols=["Id", "Pawpularity"])
    # Synthetic deterministic near-duplicate clusters simulating paired duplicates
    clusters = np.arange(len(df), dtype=np.int64)
    clusters[1::100] = clusters[0::100][: len(clusters[1::100])]
    folds = make_pawpularity_cv_splits(df, clusters, n_splits=5, seed=GLOBAL_SEED)
    assert len(folds) == len(df)
    assert set(folds.tolist()) == {0, 1, 2, 3, 4}

    fold_clusters = [set(clusters[folds == k].tolist()) for k in range(5)]
    for i in range(5):
        for j in range(i + 1, 5):
            assert len(fold_clusters[i] & fold_clusters[j]) == 0


def test_pre_outcome_feature_guard_excludes_ids_and_target() -> None:
    feats_all = get_safe_pre_outcome_features(include_mutable_snapshot=True)
    feats_static = get_safe_pre_outcome_features(include_mutable_snapshot=False)
    for forbidden in ("PetID", "RescuerID", "AdoptionSpeed"):
        assert forbidden not in feats_all
        assert forbidden not in feats_static
    assert len(feats_static) < len(feats_all)
    assert "Sterilized" not in feats_static


def test_publishable_files_contain_no_restricted_ids_or_pii() -> None:
    ad_train = pd.read_csv(ADOPTION_DIR / "train" / "train.csv", usecols=["PetID", "RescuerID"])
    ad_test = pd.read_csv(ADOPTION_DIR / "test" / "test.csv", usecols=["PetID", "RescuerID"])
    pw_train = pd.read_csv(PAWPULARITY_DIR / "train.csv", usecols=["Id"])

    rng = np.random.default_rng(GLOBAL_SEED)
    sample_pet_ids = set(rng.choice(ad_train["PetID"].astype(str).to_numpy(), size=300, replace=False))
    sample_pet_ids.update(rng.choice(ad_test["PetID"].astype(str).to_numpy(), size=150, replace=False))
    sample_rescuers = set(rng.choice(ad_train["RescuerID"].astype(str).to_numpy(), size=200, replace=False))
    sample_paw_ids = set(rng.choice(pw_train["Id"].astype(str).to_numpy(), size=200, replace=False))
    forbidden = sample_pet_ids | sample_rescuers | sample_paw_ids

    scan_dirs = [REPORTS_DIR, RESEARCH_DIR, ARTIFACTS_PUBLIC_DIR, NOTEBOOKS_DIR]
    for d in scan_dirs:
        for p in sorted(d.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in {".md", ".json", ".ipynb", ".txt"}:
                continue
            if p.suffix.lower() == ".ipynb":
                nb = json.loads(p.read_text(encoding="utf-8"))
                # Strip base64 PNG blobs before text scanning so image bytes aren't misread
                parts = []
                for cell in nb.get("cells", []):
                    parts.extend(cell.get("source", []))
                    for out in cell.get("outputs", []):
                        parts.extend(out.get("text", []))
                text = "\n".join(parts)
            else:
                text = p.read_text(encoding="utf-8")

            leaks = scan_text_for_restricted_leaks(text, forbidden_ids=forbidden)
            assert leaks == [], f"Potential leak in {p}: {leaks}"

    # Verify figures directory exists and contains expected Phase 0A publication PNGs
    figures = {p.name for p in (ARTIFACTS_PUBLIC_DIR / "figures").glob("*.png")}
    expected_phase0a = {
        "adoption_key_features.png",
        "adoption_rescuer_concentration.png",
        "adoption_speed_distribution.png",
        "cross_dataset_image_shift.png",
        "karlan_list_replication_summary.png",
        "pawpularity_distribution_and_flags.png",
    }
    assert expected_phase0a.issubset(figures)
    # Verify EDA JSONs explicitly report zero overlap/errors
    eda_ad = load_json(ARTIFACTS_PUBLIC_DIR / "eda_adoption.json")
    assert eda_ad["recommended_cv_strategy"]["max_rescuer_overlap_across_folds"] == 0
