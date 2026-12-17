"""Phase 2F compatibility tests for the real Cloudflare Workers runtime work."""

from __future__ import annotations

import json
import sys
import types
from pathlib import Path

from pawdividend.advisory import AdoptionOutcomeComparator
from pawdividend.config import PROJECT_ROOT
from pawdividend.intelligence import IntelligenceService
from pawdividend.storage import (
    DurableObjectSqlAdapter,
    DurableObjectSqlEmulator,
    portable_dump_statements,
    split_sql_statements,
)


def test_portable_dump_statements_are_self_delimiting_and_round_trip(tmp_path: Path) -> None:
    emulator = DurableObjectSqlEmulator()
    adapter = DurableObjectSqlAdapter(emulator)
    adapter.executescript(
        ["CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT) STRICT;",
         "CREATE TRIGGER cap_u BEFORE INSERT ON users WHEN (SELECT count(*) FROM users) >= 5 "
         "BEGIN SELECT RAISE(ABORT, 'workspace quota'); END;"]
    )
    adapter.execute("INSERT INTO users (id, name) VALUES (?, ?)", ("u1", "it's; quoted"))
    adapter.commit()
    statements = portable_dump_statements(emulator._conn)
    assert statements and all(s.endswith(";") for s in statements), statements
    joined = "\n".join(statements)
    assert split_sql_statements(joined) == statements
    # A fresh emulator can be seeded from the newline-joined script.
    fresh = DurableObjectSqlAdapter(DurableObjectSqlEmulator())
    fresh.executescript(joined)
    assert fresh.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"] == 1


def test_advisory_comparator_falls_back_to_bundled_module(monkeypatch, tmp_path: Path) -> None:
    model_json = (PROJECT_ROOT / "src/pawdividend/models/austin_advisory_adoption_30d.json").read_text()
    monkeypatch.setitem(sys.modules, "advisory_artifact", types.SimpleNamespace(ADVISORY_MODEL_JSON=model_json))
    comparator = AdoptionOutcomeComparator(artifact_path=tmp_path / "missing.json")
    assert comparator.available is True
    scored = comparator.score(species="Dog", age_months=30, is_mixed_breed=None, is_stray_intake=None)
    assert scored["advisory_available"] is True and scored["band"] in {"lower", "typical", "higher"}


def test_advisory_comparator_still_reports_missing_when_no_bundle(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setitem(sys.modules, "advisory_artifact", types.SimpleNamespace(ADVISORY_MODEL_JSON="not json"))
    comparator = AdoptionOutcomeComparator(artifact_path=tmp_path / "missing.json")
    assert comparator.available is False
    assert "artifact not found" in (comparator._error or "")


def test_photo_quality_tolerates_missing_file_for_runtime_without_filesystem(tmp_path: Path) -> None:
    photo = IntelligenceService().estimate_photo_quality(tmp_path / "absent.png")
    assert photo == {"rule_score": None, "has_photo": True, "photo_note": "portrait not decodable in this runtime"}


def test_governance_module_imports_without_posix_only_dependencies() -> None:
    from aifurgood import governance

    assert governance.utc_now_iso()
    if governance.resource is None:  # pragma: no cover - only in Workers/Pyodide
        try:
            governance.get_process_peak_rss_mb()
        except RuntimeError:
            pass


def test_worker_entry_contains_runtime_shims_and_has_no_secrets() -> None:
    worker = (PROJECT_ROOT / "deploy/cloudflare/worker.py").read_text()
    for token in ("run_in_threadpool", "_run_inline", "pawdividend_session", "DurableObjectSqlAdapter",
                  "WORKSPACE", "/api/session", "/api/health", "ASSETS"):
        assert token in worker, token
    assert "secure_cookie" in worker
    assert "account_id" not in worker.lower() and "api_token" not in worker.lower()
    pyproject = (PROJECT_ROOT / "deploy/cloudflare/pyproject.toml").read_text()
    for dep in ("fastapi", "numpy", "pillow", "cryptography"):
        assert dep in pyproject, dep
    staging = (PROJECT_ROOT / "scripts/41_stage_cloudflare_worker.py").read_text()
    assert "advisory_artifact.py" in staging


def test_phase_2f_evidence_recorded() -> None:
    evidence = json.loads((PROJECT_ROOT / "artifacts/public/phase2f_workers_runtime_validation.json").read_text())
    assert evidence["checks_total"] >= 25
    assert evidence["checks_passed"] == evidence["checks_total"]
    assert "workerd" in evidence["runtime"]
