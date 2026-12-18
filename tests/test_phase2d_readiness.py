"""Phase 2D product-acceptance fixes, readiness documents and deployment skeletons."""

from __future__ import annotations

import json
import re

from pawdividend.config import PROJECT_ROOT, STATIC_DIR

DOCS = (
    "reports/phase-2d-product-acceptance.md",
    "reports/phase-2d-findings.md",
    "reports/phase-2d-decision-brief.md",
    "research/phase-2d-competition-requirements.md",
    "reports/phase-2d-demo-plan.md",
    "reports/phase-2d-demo-storyboard.md",
    "reports/phase-2d-writeup-draft.md",
    "reports/phase-2d-owner-checklist.md",
    "doc/hosting-recommendation.md",
    "doc/provenance-confirmation-checklist.md",
    "doc/private-push-runbook.md",
    "doc/notebook-verification-procedure.md",
    "doc/adoption-toolkit/00-deployment-quickstart.md",
    "research/phase-2d-ai-claims-for-judges.md",
    "research/competition-official/README.md",
)


def test_phase_2d_documents_exist():
    for rel in DOCS:
        path = PROJECT_ROOT / rel
        assert path.is_file(), rel
        assert path.stat().st_size > 800, rel


def test_hidden_attribute_wins_over_component_display():
    css = (STATIC_DIR / "styles.css").read_text()
    assert "[hidden]" in css and "display: none !important" in css


def test_product_acceptance_wording_fixes_present():
    html = (STATIC_DIR / "index.html").read_text()
    js = (STATIC_DIR / "app.js").read_text()
    assert "Phase 0B holdouts" not in html
    assert "Optional for Fallback Test" not in html
    assert "Omit (Trigger Fallback)" not in html
    assert "Shelter &amp; Rescuer Intake" in html
    assert "Scenario 4: Inflated invoices" in html
    assert "Research comparison only" in js
    assert "never sets eligibility, priority or funding" in js
    assert "Unspent funds roll to approved needs" in js
    assert "Blocked: verify organisation first" in js


def test_writeup_draft_within_competition_limit():
    text = (PROJECT_ROOT / "reports/phase-2d-writeup-draft.md").read_text()
    words = len(re.findall(r"[A-Za-z0-9\u2019'-]+", text))
    assert 600 < words <= 1500, words
    for required in ("who pays", "How money reaches the rescuer", "simulated", "1,000 active"):
        assert required.lower() in text.lower(), required
    assert "strictly isolated" in text  # the SCI-01 limitation is stated, not hidden


def test_provenance_checklist_lists_seven_confirmations():
    text = (PROJECT_ROOT / "doc/provenance-confirmation-checklist.md").read_text()
    assert "Hank Marquardt" in text and "Elastic Banana" in text
    rows = re.findall(r"^\| ([1-7]) \|", text, flags=re.M)
    assert rows == [str(i) for i in range(1, 8)], rows
    for token in ("PetFinder.my competition data", "artifacts/private/", "CC BY 4.0"):
        assert token in text


def test_deployment_skeletons_are_safe_and_not_deployed():
    dockerfile = (PROJECT_ROOT / "Dockerfile").read_text()
    fly = (PROJECT_ROOT / "fly.toml").read_text()
    ignore = (PROJECT_ROOT / ".dockerignore").read_text()
    assert "requirements-serving.txt" in dockerfile
    assert "USER pawdividend" in dockerfile
    assert "PAWDIVIDEND_SECURE_COOKIES=1" in dockerfile
    assert "LIVE_MODE=1" not in dockerfile
    assert "force_https = true" in fly and "internal_port = 8000" in fly
    assert "artifacts/private" in ignore and "data" in ignore


def test_competition_archive_complete_via_authenticated_api_snapshot_and_push_matches_confirmation():
    archive = json.loads((PROJECT_ROOT / "research/competition-official/archive_manifest.json").read_text())
    # Phase 6F: the official Kaggle pages were retrieved through the authenticated API and
    # saved as research/competition-official/kaggle-competition-pages-2026-12-18.json.
    assert archive["complete"] is True
    assert all(page["present"] for page in archive["pages"].values())
    assert all(all(page["required_phrases"].values()) for page in archive["pages"].values())
    assert archive["api_snapshot"]["competition"] == "petfinder-ai-fur-good"
    push = json.loads((PROJECT_ROOT / "artifacts/public/phase2d_private_push_manifest.json").read_text())
    provenance = (PROJECT_ROOT / "doc/contributor-provenance.md").read_text()
    # Phase 3: push authorisation is only valid alongside the recorded owner confirmation.
    assert push["push_authorized"] is bool("## Recorded confirmation" in provenance)


def test_journey_review_evidence_saved():
    base = PROJECT_ROOT / "artifacts/public/phase2d_journey_review"
    data = json.loads((base / "journey_observations.json").read_text())
    personas = {step["persona"] for step in data["steps"]}
    assert {"judge", "donor", "sponsor", "shelter", "operator"} <= personas
    shots = list((base / "screenshots").glob("*.png"))
    assert len(shots) >= 15
