"""Phase 6A investigations: advisory label semantics and known defects.

The deployed intake UI currently prints the advisory comparator's P(no adoption)
value as "% adopted within 30 days". The artifact's label definition is explicit
that label=1 means no recorded adoption within 30 days. The xfail test below
expresses the expected (correct) UI semantics; it will fail until the owner
approves a production fix, which is intentionally out of scope for Phase 6A.
"""

from __future__ import annotations

import json
import re

import pytest

from pawdividend.advisory import AdoptionOutcomeComparator
from pawdividend.config import AUSTIN_ADVISORY_MODEL_PATH, PROJECT_ROOT


def test_advisory_probability_is_non_adoption_by_artifact_definition():
    artifact = json.loads(AUSTIN_ADVISORY_MODEL_PATH.read_text())
    assert artifact["objective"] == (
        "no recorded adoption at the City of Austin Animal Center within 30 days of intake"
    )
    assert "label=1 when no adoption is recorded" in artifact["label_definition"]
    result = AdoptionOutcomeComparator().score(
        species="Dog", age_months=30.0, is_mixed_breed=True, is_stray_intake=False
    )
    assert result["advisory_available"] is True
    assert 0.0 <= result["comparator_probability"] <= 1.0
    # The probability is a non-adoption probability; an "adopted" display must complement it.
    assert "absence of a recorded adoption" in result["target"]


@pytest.mark.xfail(
    reason=(
        "Phase 6A known defect: intake UI prints comparator_probability (P(no adoption)) "
        "as '% adopted within 30 days'; production fix awaits owner approval"
    ),
    strict=True,
)
def test_intake_ui_reports_adoption_probability_without_inversion():
    app_js = (PROJECT_ROOT / "src" / "pawdividend" / "static" / "app.js").read_text()
    lines = app_js.splitlines()
    idx = next(i for i, line in enumerate(lines) if "adopted within 30 days" in line)
    context = "\n".join(lines[max(0, idx - 2) : idx + 2])
    if "not adopted within 30 days" in context:
        return
    assert re.search(r"1\s*-\s*(?:Number\()?\s*adv\.comparator_probability", context), (
        "UI must display 1 - comparator_probability as '% adopted' or re-word as '% not adopted'"
    )
