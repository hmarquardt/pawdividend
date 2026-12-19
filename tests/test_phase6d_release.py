"""Phase 6D release checks: dataset snapshot, final notebook, metadata and guides."""
from __future__ import annotations

import json

from pawdividend.config import PROJECT_ROOT


def _manifest() -> dict:
    return json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6d_dataset_manifest.json").read_text())


def test_dataset_manifest_is_scoped_to_redistributable_sources():
    manifest = _manifest()
    assert manifest["snapshot_version"] == "v1.1.0"
    files = manifest["files"]
    assert len(files) == 16
    joined = " ".join(files)
    assert "sonoma" not in joined.lower() and "dallas" not in joined.lower()
    for token in ("austin_intakes", "austin_outcomes", "long_beach", "louisville", "karlan",
                  "shelter_episodes_three_shelters", "model_care_runway_release_v1", "agg_phase6b_release_candidate"):
        assert any(token in name for name in files), token
    for entry in files.values():
        assert len(entry["sha256"]) == 64 and entry["bytes"] > 0
    sanitized = {name: entry for name, entry in files.items() if entry.get("sanitized")}
    assert len(sanitized) == 4
    for name in ("austin_intakes", "austin_outcomes", "long_beach", "louisville"):
        assert any(name in key for key in sanitized), name
    removed = {token for entry in sanitized.values() for token in entry["columns_removed"]}
    for token in ("name", "animal_name", "found_location", "crossing", "latitude", "longitude", "geopoint", "sourcezipcode"):
        assert token in removed, token
    assert manifest["sanitization"]["files_sanitized"] == sorted(sanitized)
    assert files["pawdividend_karlan_list_AER_merged.dta"].get("sanitized") is False
    retrain = manifest["retrain_verification"]
    assert retrain["reproduced_within_1e-6"] is True
    assert retrain["max_abs_metric_difference"] == 0.0
    assert retrain["episodes"] == 249262
    assert manifest["kaggle_dataset_id"].startswith("hmarquardt/")


def test_final_notebook_is_complete_and_free_of_local_paths_or_credentials():
    notebook = json.loads((PROJECT_ROOT / "notebooks" / "pawdividend_competition_notebook.ipynb").read_text())
    blob = json.dumps(notebook)
    headings = (
        "## 1. The fundraising problem", "## 2. PetFinder.my dataset exploration",
        "## 3. Donor-matching experiments", "## 4. External shelter data",
        "## 5. Care Runway release model: training", "## 6. Chronological validation",
        "## 7. External-domain performance", "## 8. Compact export",
        "## 9. Fundraising-target calculation", "## 10. What the model does not decide",
        "## 11. Limitations", "## Appendix",
    )
    for heading in headings:
        assert heading in blob, heading
    assert "/Users/hmarquardt" not in blob and "/tmp/" not in blob
    assert "KAGGLE_API_TOKEN" not in blob and "kaggle.json" not in blob
    assert "LGBMClassifier" in blob and "build_training_arrays" in blob
    assert "EXPECTED_SHA256" in blob and "Checksum mismatch" in blob
    assert len(notebook["cells"]) >= 30


def test_release_kernel_metadata_is_public_cpu_only_and_uses_release_dataset():
    record = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6d_notebook_build.json").read_text())
    meta = record["kernel_metadata"]
    # Phase 6G: the public release kernel is executed on Kaggle CPU with internet disabled
    # and references only the sanitised release dataset.
    assert meta["is_private"] is False
    assert meta["enable_gpu"] is False and meta["enable_internet"] is False
    assert meta["dataset_sources"] == ["hmarquardt/pawdividend-care-runway-data-release"]
    assert meta["kernel_type"] == "notebook" and meta["language"] == "python"
    assert meta["title"].lower().replace(" ", "-") == "pawdividend-competition-notebook-release"
    assert record["expected_snapshot_files_verified_in_notebook"] == 16
    assert record["snapshot_version"] == "v1.1.0"


def test_executed_notebook_evidence_checks_pass():
    evidence = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6d_notebook_execution.json").read_text())
    assert evidence["cell_errors"] == []
    assert evidence["figure_outputs"] >= 8
    assert all(evidence["checks"].values())
    assert evidence["reproduced"]["adoption_brier_84"] == "0.1735"
    assert evidence["reproduced"]["retrained_vs_deployed_artifact_max_abs_probability_difference"] == "0.0"


def test_sync_and_provenance_guides_cover_requirements():
    guide = (PROJECT_ROOT / "doc" / "kaggle-sync-and-reproducibility-guide.md").read_text()
    for token in ("File → Link to GitHub", "kernels push", "kernels status", "kernels output",
                  "datasets create", "datasets version", "kaggle auth login", "KAGGLE_API_TOKEN",
                  "kernel-metadata.json", "dataset-metadata.json", "--keep-tabular", "is_private"):
        assert token in guide, token
    provenance = (PROJECT_ROOT / "research" / "phase6d-dataset-provenance.md").read_text()
    for token in ("Sonoma", "Dallas", "PetFinder", "CC BY 4.0", "PDDL", "CC0 1.0", "Public domain", "MIT"):
        assert token in provenance, token
    state_path = PROJECT_ROOT / "artifacts" / "public" / "phase6d_kaggle_execution.json"
    if state_path.exists():
        state = json.loads(state_path.read_text())
        assert "actions" in state and "generated_at_utc" in state


def test_kaggle_execution_recorded_and_verified():
    state = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6d_kaggle_execution.json").read_text())
    assert state["execution_status"] == "COMPLETE"
    assert state["executed_version_identifier"] == "2"
    assert state["kernel_url"] == "https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook"
    assert state["dataset_url"] == "https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data"
    assert state["checks_passed"] == state["checks_total"] and all(state["checks"].values())
    assert state["execution"]["figure_outputs"] == 8
    meta = state["execution"]["kernel_metadata"]
    assert meta["is_private"] is True and meta["enable_gpu"] is False and meta["enable_internet"] is False
    assert state["reproduced"]["max_metric_discrepancy_vs_recorded_phase6b"] == "0.0"
    assert state["reproduced"]["retrained_vs_deployed_artifact_max_abs_probability_difference"] == "0.0"
    assert state["reproduced"]["adoption_brier_84"] == "0.1735"
    assert state["reproduced"]["adoption_auroc_84"] == "0.8154"
    assert (PROJECT_ROOT / "artifacts" / "public" / "phase6d_kaggle_execution_log.txt").is_file()
