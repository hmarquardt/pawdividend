"""Tests verifying dataset presence, integrity, checksums, and aggregate inventory artifacts."""

from __future__ import annotations

import pandas as pd

from aifurgood.config import (
    ADOPTION_DIR,
    ARTIFACTS_PUBLIC_DIR,
    EXTERNAL_DATA_DIR,
    PAWPULARITY_DIR,
    PROJECT_ROOT,
)
from aifurgood.governance import load_json, sha256_file


def test_competition_datasets_present_and_intact() -> None:
    assert (ADOPTION_DIR / "train" / "train.csv").exists()
    assert (ADOPTION_DIR / "test" / "test.csv").exists()
    assert (PAWPULARITY_DIR / "train.csv").exists()
    assert (PAWPULARITY_DIR / "test.csv").exists()

    inv = load_json(ARTIFACTS_PUBLIC_DIR / "data_inventory.json")
    assert inv["directory_summary"]["adoption_prediction_is_empty"] is False
    assert inv["adoption_prediction"]["tabular"]["train"]["row_count"] == 14993
    assert inv["adoption_prediction"]["tabular"]["test"]["row_count"] == 3972
    assert inv["adoption_prediction"]["media_and_json"]["train_images"]["corrupt_count"] == 0
    assert inv["adoption_prediction"]["media_and_json"]["test_images"]["corrupt_count"] == 0
    assert inv["pawpularity_score"]["tabular"]["train"]["row_count"] == 9912
    assert inv["pawpularity_score"]["images"]["train"]["corrupt_count"] == 0


def test_lookup_tables_are_exact_triplicates() -> None:
    inv = load_json(ARTIFACTS_PUBLIC_DIR / "data_inventory.json")
    lookups = inv["adoption_prediction"]["lookup_tables"]
    assert lookups["breed_labels"]["all_byte_identical"] is True
    assert lookups["color_labels"]["all_byte_identical"] is True
    assert lookups["state_labels"]["all_byte_identical"] is True


def test_external_datasets_verified_and_checksummed() -> None:
    manifest = load_json(ARTIFACTS_PUBLIC_DIR / "external_data_manifest.json")
    checksums = load_json(ARTIFACTS_PUBLIC_DIR / "dataset_checksums.json")

    by_id = {d["dataset_id"]: d for d in manifest["datasets"]}
    assert "karlan_list_2007" in by_id
    assert by_id["karlan_list_2007"]["license_spdx"] == "CC0-1.0"
    karlan_path = EXTERNAL_DATA_DIR / "karlan_list_2007" / "AER merged.dta"
    assert karlan_path.exists()
    assert karlan_path.stat().st_size == 5367918
    assert sha256_file(karlan_path) == by_id["karlan_list_2007"]["files"][0]["sha256"]

    assert "austin_animal_center_2013_2025" in by_id
    assert by_id["austin_animal_center_2013_2025"]["license_spdx"] == "PUBLIC_DOMAIN"
    for f_entry in by_id["austin_animal_center_2013_2025"]["files"]:
        p = PROJECT_ROOT / f_entry["path"]
        assert p.exists()
        assert sha256_file(p) == f_entry["sha256"]

    # Verify every competition/doc checksum in dataset_checksums.json matches current disk state
    for entry in checksums["competition_and_doc_files"]:
        p = PROJECT_ROOT / entry["path"]
        assert p.exists()
        assert sha256_file(p) == entry["sha256"]

    # Confirm Karlan & List row count
    kl_df = pd.read_stata(karlan_path, convert_categoricals=False)
    assert len(kl_df) == 50083
