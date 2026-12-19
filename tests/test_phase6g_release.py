"""Phase 6G public-release checks: release dataset/kernel, URLs and evidence."""
from __future__ import annotations

import json

from pawdividend.config import PROJECT_ROOT

RELEASE_DATASET = "https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data-release"
RELEASE_KERNEL = "https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook-release"
RELEASE_DATASET_ID = "hmarquardt/pawdividend-care-runway-data-release"


def test_release_execution_record_is_complete_public_and_matches_deployed_metrics():
    record = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6g_release_kaggle_execution.json").read_text())
    assert record["execution_status"] == "COMPLETE"
    assert record["executed_version_identifier"] == "1"
    assert record["kernel_url"] == RELEASE_KERNEL
    assert record["dataset_url"] == RELEASE_DATASET
    assert record["kernel_visibility"] == "public"
    assert record["dataset_visibility"] == "public"
    checks = record["checks"]
    assert record["checks_passed"] == record["checks_total"] == len(checks)
    assert all(checks.values())
    assert checks["snapshot_checksums_verified"] is True
    assert checks["cpu_internet_off"] is True
    assert checks["visibility_matches_expected"] is True
    reproduced = record["reproduced"]
    assert reproduced["adoption_brier_84"] == "0.1735"
    assert reproduced["adoption_auroc_84"] == "0.8154"
    assert reproduced["duration_mae_days"] == "16.8867"
    assert reproduced["max_metric_discrepancy_vs_recorded_phase6b"] == "0.0"
    assert reproduced["retrained_vs_deployed_artifact_max_abs_probability_difference"] == "0.0"
    assert reproduced["snapshot_version"] == "v1.1.0"
    meta = record["execution"]["kernel_metadata"]
    assert meta["is_private"] is False
    assert meta["dataset_sources"] == [RELEASE_DATASET_ID]
    assert meta["enable_gpu"] is False and meta["enable_internet"] is False
    assert (PROJECT_ROOT / "artifacts" / "public" / "phase6g_release_kaggle_execution_log.txt").is_file()


def test_manifest_points_to_release_dataset_and_keeps_private_assets_intact():
    manifest = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6d_dataset_manifest.json").read_text())
    assert manifest["kaggle_dataset_id"] == RELEASE_DATASET_ID
    assert manifest["snapshot_version"] == "v1.1.0"
    assert manifest["file_count"] == 16
    audit = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6f_dataset_pii_audit.json").read_text())
    assert audit["snapshot_version"] == "v1.1.0"
    assert all(audit["checks"].values())
    assert audit["reharmonization"]["identical_to_snapshot_parquet"] is True
    # The original private research dataset/kernel records are preserved (not deleted).
    private_record = json.loads((PROJECT_ROOT / "artifacts" / "public" / "phase6d_kaggle_execution.json").read_text())
    assert private_record["executed_version_identifier"] == "2"
    assert private_record["kernel_url"] == "https://www.kaggle.com/code/hmarquardt/pawdividend-competition-notebook"
    assert private_record["dataset_url"] == "https://www.kaggle.com/datasets/hmarquardt/pawdividend-care-runway-data"


def test_public_docs_use_release_urls_and_writeup_stays_within_word_limit():
    for rel in ("README.md", "reports/phase-5a-judge-readme.md", "reports/phase-5a-final-writeup.md",
                "reports/phase-6f-youtube-upload-package.md", "doc/kaggle-sync-and-reproducibility-guide.md",
                "research/phase-6f-official-requirements-reconciliation.md"):
        text = (PROJECT_ROOT / rel).read_text()
        assert "pawdividend-care-runway-data-release" in text, rel
        assert "pawdividend-competition-notebook-release" in text, rel
    writeup = (PROJECT_ROOT / "reports/phase-5a-final-writeup.md").read_text()
    assert len(writeup.split()) <= 1500
