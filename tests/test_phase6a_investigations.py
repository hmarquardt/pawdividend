"""Phase 6A/6B investigations: advisory label semantics (defect fixed in Phase 6B).

The advisory comparator artifact defines label=1 as no recorded adoption within 30 days,
so ``comparator_probability`` is P(no adoption). Phase 6B added the explicit complement
``adopted_within_30d_probability`` and the intake UI displays the adoption probability.
"""

from __future__ import annotations

import json
import re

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
    assert "absence of a recorded adoption" in result["target"]
    # Phase 6B: complement exposed explicitly and consistent with the non-adoption value.
    assert abs(
        result["adopted_within_30d_probability"] - (1.0 - result["comparator_probability"])
    ) <= 1e-4
    assert "comparator_probability is P(no recorded adoption" in result["probability_semantics"]


def test_intake_ui_reports_adoption_probability_without_inversion():
    app_js = (PROJECT_ROOT / "src" / "pawdividend" / "static" / "app.js").read_text()
    lines = app_js.splitlines()
    idx = next(i for i, line in enumerate(lines) if "adopted within 30 days" in line)
    context = "\n".join(lines[max(0, idx - 3) : idx + 2])
    if "not adopted within 30 days" in context:
        return
    assert re.search(
        r"1\s*-\s*(?:Number\()?\s*adv\.comparator_probability"
        r"|adv\.adopted_within_30d_probability",
        context,
    ), (
        "UI must display the adoption probability (adopted_within_30d_probability or "
        "1 - comparator_probability) or re-word as '% not adopted'"
    )
