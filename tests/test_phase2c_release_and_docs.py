"""Phase 2C release-artifact, licence and documentation regressions."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from pawdividend.config import PROJECT_ROOT


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_runtime_manifest_matches_files():
    manifest = json.loads(
        (PROJECT_ROOT / "artifacts/public/phase2c_runtime_release_manifest.json").read_text()
    )
    assert manifest["runtime_file_count"] == len(manifest["runtime_files"])
    for entry in manifest["runtime_files"]:
        path = PROJECT_ROOT / entry["path"]
        assert path.is_file(), entry["path"]
        assert _sha(path) == entry["sha256"], entry["path"]
        assert not entry["path"].startswith("artifacts/private")
        assert "data/" not in entry["path"]
        assert not entry["path"].endswith((".db", ".onnx", ".md", ".pkl", ".npy"))


def test_dist_has_no_private_material():
    dist = PROJECT_ROOT / "dist"
    if not dist.is_dir():
        pytest.skip("dist not built")
    files = [p for p in dist.rglob("*") if p.is_file()]
    assert files
    for path in files:
        assert path.suffix.lower() not in {".md", ".db", ".sqlite", ".onnx", ".pkl", ".npy", ".parquet"}
        assert not any(part in {"notebooks", "reports", "data", "skills", "tests"} for part in path.parts)
    assert (dist / "index.html").is_file()
    assert (dist / "404.html").is_file()
    assert (dist / "robots.txt").is_file()
    assert (dist / "sitemap.xml").is_file()
    assert (dist / "static/social-card.png").is_file()
    assert (dist / "static/analytics.js").is_file()
    # Phase 4.1: the deployable artifact must NOT be a static design-preview build.
    assert "pawdividend-static-preview" not in (dist / "index.html").read_text()


def test_licences_exist_and_do_not_cover_restricted_material():
    license_text = (PROJECT_ROOT / "LICENSE").read_text()
    docs = (PROJECT_ROOT / "LICENSE-DOCS").read_text()
    notices = (PROJECT_ROOT / "THIRD_PARTY_NOTICES.md").read_text()
    assert "MIT License" in license_text and "Permission is hereby granted" in license_text
    assert "does NOT extend" in license_text and "PetFinder" in license_text
    assert "Creative Commons Attribution 4.0" in docs and "Excluded" in docs
    for needle in ("PetFinder", "City of Austin", "mobilenet_v3_large_emb.onnx", "phase2c_sbom.json"):
        assert needle in notices


def test_required_documents_exist():
    for rel in (
        "README.md", "AGENTS.md", "LICENSE", "LICENSE-DOCS", "THIRD_PARTY_NOTICES.md",
        ".env.example", "requirements-serving.txt", ".github/workflows/ci.yml",
        "doc/deployment.md", "doc/release-allowlist.md", "doc/integration-guide.md",
        "doc/advisory-model-card.md", "doc/contributor-provenance.md",
        "doc/physical-device-acceptance-checklist.md", "doc/web-project-standard-compliance.md",
        "doc/adr-0002-hosting-and-runtime-architecture.md",
        "research/phase-2c-competition-verification.md",
        "research/phase-2c-fundraising-economics.md",
        "research/publishing-registry-entry.proposed.json",
        "artifacts/public/phase2c_sbom.json",
    ):
        assert (PROJECT_ROOT / rel).is_file(), rel


def test_wps_matrix_covers_all_twenty_eight_items():
    matrix = (PROJECT_ROOT / "doc/web-project-standard-compliance.md").read_text()
    for number in range(1, 29):
        assert re.search(rf"\| WPS-{number:02d} \|", matrix), f"WPS-{number:02d} missing"
    assert matrix.count("**Met") >= 22


def test_agent_guidance_references_the_standard_and_gates():
    agents = (PROJECT_ROOT / "AGENTS.md").read_text()
    assert "skills/web-project-standard/SKILL.md" in agents
    assert "PAWDIVIDEND_LIVE_MODE" in agents and "release-allowlist" in agents
    readme = (PROJECT_ROOT / "README.md").read_text()
    assert "pawdividend.elasticbanana.com" in readme
    assert "LIVE_FUNDRAISING_ENABLED = False" in readme
    deployment = (PROJECT_ROOT / "doc/deployment.md").read_text()
    assert "Rollback procedure" in deployment and "workflow_dispatch" in deployment


def test_no_stale_falsification_wording_in_active_documents():
    for rel in ("README.md", "AGENTS.md", "reports/demo-storyboard.md",
                "research/phase-2b-claims-and-economics.md", "doc/product-definition.md",
                "src/pawdividend/intelligence.py"):
        text = (PROJECT_ROOT / rel).read_text().lower()
        assert "falsif" not in text, rel
    notebook = (PROJECT_ROOT / "notebooks/phase_1_kaggle_reproducible.ipynb").read_text()
    assert "SUPERSEDED" in notebook
    assert "falsification" not in notebook.lower()


def test_ci_workflow_keeps_the_deployment_gate_closed():
    workflow = (PROJECT_ROOT / ".github/workflows/ci.yml").read_text()
    assert "validate:" in workflow and "deploy:" in workflow
    assert "workflow_dispatch" in workflow
    assert "PAWDIVIDEND_DEPLOY_ENABLED" in workflow
    assert "exit 1" in workflow


def test_sbom_lists_the_runtime_packages():
    sbom = json.loads((PROJECT_ROOT / "artifacts/public/phase2c_sbom.json").read_text())
    assert sbom["bomFormat"] == "CycloneDX"
    names = {c["name"] for c in sbom["components"]}
    assert {"fastapi", "uvicorn", "pillow", "numpy", "cryptography"} <= names
    assert len(sbom["components"]) == 20
    assert "NOT RUN" in sbom["metadata_extra"]["os_package_scan"]


import pytest  # noqa: E402  (kept after helpers for readability)
