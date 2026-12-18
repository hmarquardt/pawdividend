"""Advisory Austin 30-day adoption-outcome comparator (research signal only).

This module scores a public-domain City of Austin fit exported as a plain JSON tree
ensemble. It is deliberately separate from :mod:`pawdividend.intelligence` (documented
welfare rules) so that welfare need and adoption difficulty never collapse into one
number, and so that no score can influence eligibility, funding or ranking.

If the artifact is missing, malformed or the intake inputs are incomplete, the
comparator abstains and returns the documented rules-based fallback text.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from pawdividend.config import AUSTIN_ADVISORY_MODEL_PATH, CANONICAL_ORIGIN, PARENT_BRAND

ADVISORY_SCHEMA = "pawdividend.advisory.austin_30d.v1"
FEATURE_ORDER = (
    "cat", "log_age", "log_age_sq", "cat_log_age", "age_missing",
    "mixed", "breed_missing", "stray", "intake_type_missing",
)

FALLBACK_MESSAGE = (
    "Advisory comparator unavailable. Ranking and funding in PawDividend use documented "
    "welfare rules plus operator review; no adoption estimate is required."
)

NOT_FOR = (
    "eligibility or approval decisions",
    "funding, matching or reversion allocation",
    "any Malaysian, shelter or rescue population estimate",
    "individual animal welfare judgements",
)


def advisory_public_metadata() -> dict[str, Any]:
    """Static, user-facing description of what the comparator is and is not."""
    return {
        "name": "Austin 30-day adoption-outcome comparator",
        "evidence_type": "derived",
        "source_population": "City of Austin Animal Center public-domain intake and outcome records (dogs and cats)",
        "horizon_days": 30,
        "target": "absence of a recorded adoption at the Austin shelter within 30 days of intake",
        "probability_semantics": (
            "comparator_probability is P(no recorded adoption within 30 days); "
            "adopted_within_30d_probability is its complement (P(adopted within 30 days))."
        ),
        "not_for": list(NOT_FOR),
        "funding_coupling": "none",
        "disclaimer": (
            "Research comparator trained on one US municipal shelter. It is not a Malaysian "
            "adoption probability, not a welfare judgement, and it cannot approve, deny or "
            "re-prioritise a funding need."
        ),
        "canonical_origin": CANONICAL_ORIGIN,
        "parent_brand": PARENT_BRAND,
    }


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    z = math.exp(value)
    return z / (1.0 + z)


def comparator_features(
    *, species: str | None, age_months: float | None,
    is_mixed_breed: bool | None, is_stray_intake: bool | None,
) -> list[float]:
    """Replicate the frozen protocol feature map exactly (phase-2b-austin-protocol)."""
    cat = 1.0 if species == "Cat" else 0.0
    if age_months is None:
        age_value, age_missing = 0.0, 1.0
    else:
        age_value = float(min(max(float(age_months), 0.0), 240.0))
        age_missing = 0.0
    log_age = math.log1p(age_value)
    return [
        cat,
        log_age,
        log_age * log_age,
        cat * log_age,
        age_missing,
        1.0 if is_mixed_breed else 0.0,
        1.0 if is_mixed_breed is None else 0.0,
        1.0 if is_stray_intake else 0.0,
        1.0 if is_stray_intake is None else 0.0,
    ]


def _tree_leaf(tree: dict[str, Any], values: list[float]) -> float:
    node = tree
    guard = 0
    while "leaf_value" not in node:
        guard += 1
        if guard > 64:  # defensive: malformed artifact
            raise ValueError("advisory tree depth exceeded")
        feature = values[int(node["split_feature"])]
        threshold = float(node["threshold"])
        default_left = bool(node.get("default_left", True))
        go_left = default_left if math.isnan(feature) else feature <= threshold
        node = node["left_child"] if go_left else node["right_child"]
    return float(node["leaf_value"])


def _bundled_artifact() -> dict[str, Any] | None:
    """Phase 2F: Cloudflare Python Workers bundle assets as modules, not a filesystem.

    The deployable Worker ships ``advisory_artifact.ADVISORY_MODEL_JSON`` generated
    from the same public-domain artifact. Standalone mode reads the JSON file first.
    """
    try:
        from advisory_artifact import ADVISORY_MODEL_JSON  # type: ignore[import-not-found]
    except ImportError:
        return None
    try:
        return json.loads(ADVISORY_MODEL_JSON)
    except json.JSONDecodeError:
        return None


class AdoptionOutcomeComparator:
    """Pure-Python scorer for the exported public-domain Austin comparator."""

    def __init__(self, artifact_path: Path | None = None) -> None:
        self.artifact_path = Path(artifact_path or AUSTIN_ADVISORY_MODEL_PATH)
        self._artifact: dict[str, Any] | None = None
        self._error: str | None = None
        self._load()

    def _load(self) -> None:
        try:
            payload = json.loads(self.artifact_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            payload = _bundled_artifact()
            if payload is None:
                self._error = f"artifact not found: {self.artifact_path.name}"
                return
        except (json.JSONDecodeError, OSError) as exc:
            self._error = f"artifact unreadable: {type(exc).__name__}"
            return
        required = {"schema", "trees", "calibration", "feature_order", "provenance", "bands"}
        if not required.issubset(payload):
            self._error = "artifact missing required sections"
            return
        if payload["schema"] != ADVISORY_SCHEMA or tuple(payload["feature_order"]) != FEATURE_ORDER:
            self._error = "artifact schema or feature order does not match this runtime"
            return
        self._artifact = payload

    @property
    def available(self) -> bool:
        return self._artifact is not None

    def availability(self) -> dict[str, Any]:
        if self._artifact is None:
            return {"advisory_available": False, "reason": self._error,
                    "fallback": FALLBACK_MESSAGE, **advisory_public_metadata()}
        artifact = self._artifact
        return {
            "advisory_available": True,
            "artifact_id": artifact.get("artifact_id"),
            "artifact_schema": artifact["schema"],
            "model_family": artifact.get("model_family"),
            "population": artifact.get("population"),
            "horizon_days": artifact.get("horizon_days", 30),
            "limitations": list(artifact.get("limitations", [])),
            **advisory_public_metadata(),
        }

    def raw_score(self, features: list[float]) -> float:
        if self._artifact is None:
            raise RuntimeError(self._error or "advisory artifact unavailable")
        return sum(_tree_leaf(item["tree_structure"], features) for item in self._artifact["trees"])

    def score(
        self, *, species: str | None, age_months: float | None,
        is_mixed_breed: bool | None, is_stray_intake: bool | None,
    ) -> dict[str, Any]:
        """Return an advisory comparator record. Never raises for missing inputs."""
        meta = advisory_public_metadata()
        if self._artifact is None:
            return {"advisory_available": False, "abstained": True, "reason": self._error,
                    "fallback": FALLBACK_MESSAGE, **meta}
        missing = []
        if species not in {"Dog", "Cat"}:
            missing.append("species")
        if age_months is None:
            missing.append("age_months")
        if missing:
            return {
                "advisory_available": False, "abstained": True,
                "reason": "intake inputs incomplete: " + ", ".join(missing),
                "fallback": FALLBACK_MESSAGE, **meta,
            }
        features = comparator_features(
            species=species, age_months=age_months,
            is_mixed_breed=is_mixed_breed, is_stray_intake=is_stray_intake,
        )
        raw = self.raw_score(features)
        calibration = self._artifact["calibration"]
        probability = _sigmoid(float(calibration["intercept"]) + float(calibration["coef"]) * raw)
        bands = self._artifact["bands"]
        if probability < float(bands["lower_below"]):
            band, band_label = "lower", "Lower non-adoption than typical (Austin comparator)"
        elif probability >= float(bands["higher_at_or_above"]):
            band, band_label = "higher", "Higher non-adoption than typical (Austin comparator)"
        else:
            band, band_label = "typical", "Typical non-adoption range (Austin comparator)"
        return {
            "advisory_available": True,
            "abstained": False,
            "artifact_id": self._artifact.get("artifact_id"),
            "comparator_probability": round(probability, 4),
            "adopted_within_30d_probability": round(1.0 - probability, 4),
            "band": band,
            "band_label": band_label,
            "unknown_inputs": [
                name for name, value in (
                    ("is_mixed_breed", is_mixed_breed), ("is_stray_intake", is_stray_intake),
                ) if value is None
            ],
            "inputs_used": {
                "species": species, "age_months": float(age_months),
                "is_mixed_breed": is_mixed_breed, "is_stray_intake": is_stray_intake,
            },
            "limitations": list(self._artifact.get("limitations", [])),
            **meta,
        }

