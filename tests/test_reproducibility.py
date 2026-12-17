"""Tests verifying deterministic seeding, schema validation, and Git isolation."""

from __future__ import annotations

import subprocess

from aifurgood.config import GLOBAL_SEED, PROJECT_ROOT, RESEARCH_DIR, derive_seed
from aifurgood.governance import utc_now_iso, validate_experiment_record


def test_deterministic_seed_derivation() -> None:
    assert GLOBAL_SEED == 42
    s1 = derive_seed("EXP-001")
    s2 = derive_seed("EXP-001")
    s3 = derive_seed("EXP-002")
    assert s1 == s2
    assert s1 != s3
    assert isinstance(s1, int) and 0 <= s1 < 2**32


def test_experiment_result_schema_validation() -> None:
    schema_path = RESEARCH_DIR / "experiment-result-schema.json"
    valid_rec = {
        "experiment_id": "EXP-001",
        "hypothesis_id": "H1",
        "timestamp_utc": utc_now_iso(),
        "seed": derive_seed("EXP-001"),
        "dataset_id": "petfinder-adoption-prediction",
        "dataset_checksum_sha256": "a" * 64,
        "split_strategy": "StratifiedGroupKFold(n_splits=5, group='RescuerID')",
        "model_family": "LightGBM",
        "evidence_type": "observed",
        "publishability": "public_aggregate",
        "leakage_checks_passed": True,
        "metrics": {"oof_qwk": 0.35},
        "resource_usage": {"wall_seconds": 4.2, "peak_rss_mb": 210.5, "cpu_threads": 4},
    }
    assert validate_experiment_record(valid_rec, schema_path=schema_path) == []

    invalid_rec = dict(valid_rec)
    invalid_rec["evidence_type"] = "fabricated"
    errs = validate_experiment_record(invalid_rec, schema_path=schema_path)
    assert len(errs) >= 1


def test_git_isolation_and_gitignore_protections() -> None:
    remote_res = subprocess.run(
        ["git", "-C", str(PROJECT_ROOT), "remote", "-v"],
        capture_output=True,
        text=True,
        check=True,
    )
    remotes = [ln for ln in remote_res.stdout.splitlines() if ln.strip()]
    # Phase 3: the owner authorised the initial private push; only the approved repository may be configured.
    assert all("hmarquardt/pawdividend" in ln for ln in remotes), remotes

    protected_paths = [
        "data/petfinder-adoption-prediction/train/train.csv",
        "data/external/karlan_list_2007/AER merged.dta",
        "artifacts/private/test.json",
        ".venv",
        ".env",
        "archive.zip",
    ]
    ignore_res = subprocess.run(
        ["git", "-C", str(PROJECT_ROOT), "check-ignore", "-v", *protected_paths],
        capture_output=True,
        text=True,
        check=True,
    )
    ignored_lines = [ln for ln in ignore_res.stdout.splitlines() if ln.strip()]
    assert len(ignored_lines) == len(protected_paths)
