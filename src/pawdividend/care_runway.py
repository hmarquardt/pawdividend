"""Care runway and fundraising-target planner — pure-Python scoring (planning estimate only).

This module scores a public-domain multi-shelter export as compact JSON trees. It is
deliberately separate from :mod:`pawdividend.intelligence` (documented welfare rules) and
from :mod:`pawdividend.advisory` so that a planning estimate can never influence
eligibility, priority, ranking, matching or funding. The operator supplies the daily care
cost, sees a suggested target and can edit or override it freely.

If the artifact is missing, malformed or the species input is absent, the planner abstains
and returns the documented rules-based fallback message.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from pawdividend.config import CARE_RUNWAY_MODEL_PATH, CANONICAL_ORIGIN, PARENT_BRAND

CARE_RUNWAY_SCHEMA = "pawdividend.care_runway.v1"
FEATURE_ORDER = (
    "cat", "log_age", "log_age_sq", "age_missing",
    "mixed", "mixed_missing", "neutered", "neutered_missing",
    "it_stray", "it_owner", "it_other",
    "cond_normal", "cond_injured", "cond_sick", "cond_other",
    "week",
)
CLASS_NAMES = ("no_event", "adoption", "transfer_other", "return_to_owner", "euthanasia_died")
HORIZON_WEEKS = 12
HORIZON_DAYS = 84
TYPICAL_TARGET_QUANTILE = 0.8
CONSERVATIVE_TARGET_QUANTILE = 0.9

FALLBACK_MESSAGE = (
    "Care runway planning estimate unavailable. Documented welfare rules and operator "
    "judgement still apply; no care-runway estimate is required to submit a need."
)

NOT_FOR = (
    "eligibility, approval, prioritisation or ranking decisions",
    "funding, matching or reversion allocation",
    "a Malaysian adoption, care-cost or fundraising prediction",
    "a guarantee of fundraising coverage or of future care duration",
    "individual animal welfare judgements",
)

SCENARIO_LABELS = {
    "typical": "Typical planning target — 80th-percentile days to exit",
    "conservative": "Conservative planning target — 90th-percentile days to exit",
}

def care_runway_public_metadata() -> dict[str, Any]:
    """Static, user-facing description of what the planning estimate is and is not."""
    return {
        "name": "Care runway & fundraising target planner (US multi-shelter planning estimate)",
        "evidence_type": "estimated",
        "source_population": (
            "US public shelter intake and outcome records from Austin (TX), Long Beach (CA) "
            "and Louisville (KY); operators supply daily care cost."
        ),
        "external_evaluation_domains": ["Sonoma County (CA)", "Dallas (TX)"],
        "external_evaluation_note": (
            "External evaluation domains were examined in Phase 6A.1 and Phase 6B; they are "
            "previously examined external domains, not prospectively untouched holdouts."
        ),
        "horizon_days": HORIZON_DAYS,
        "target": (
            "weekly competing-risks probabilities of adoption, transfer/other exit, "
            "return to owner and euthanasia/died"
        ),
        "probability_semantics": (
            "The central 80% interval is the 10th-to-90th percentile range of predicted days "
            "to exit (its coverage is the share of observed durations inside it). The "
            "80th-percentile fundraising target is a different statistic: the share of "
            "observed durations at or below the 80th-percentile day estimate. Neither is a "
            "guarantee of fundraising coverage."
        ),
        "not_for": list(NOT_FOR),
        "funding_coupling": "none",
        "operator_override": (
            "The suggested target is a starting planning estimate only. Operators can edit "
            "or replace it before submitting a funding need."
        ),
        "cross_jurisdiction": (
            "For new jurisdictions (including Malaysia) this is an explicitly labelled planning "
            "estimate from US shelter data: use the conservative scenario or an operator "
            "override; no local calibration is claimed."
        ),
        "disclaimer": (
            "Planning estimate trained on US public shelter data. It is not a Malaysian "
            "prediction, not a guarantee of fundraising coverage, and it never sets "
            "eligibility, priority, ranking or funding."
        ),
        "canonical_origin": CANONICAL_ORIGIN,
        "parent_brand": PARENT_BRAND,
    }


def planning_features(
    *,
    species: str | None,
    age_months: float | None,
    is_mixed_breed: bool | None,
    is_neutered: bool | None,
    intake_type: str | None,
    intake_condition: str | None,
    week: int,
) -> list[float]:
    """Replicate the frozen multi-shelter feature map (Phase 6A.1) for one week."""
    cat = 1.0 if species == "Cat" else 0.0
    if age_months is None:
        age_value, age_missing = 0.0, 1.0
    else:
        age_value = min(max(float(age_months), 0.0), 240.0)
        age_missing = 0.0
    log_age = math.log1p(age_value)
    mixed = 0.0 if is_mixed_breed is None else (1.0 if is_mixed_breed else 0.0)
    mixed_missing = 1.0 if is_mixed_breed is None else 0.0
    neutered = 0.0 if is_neutered is None else (1.0 if is_neutered else 0.0)
    neutered_missing = 1.0 if is_neutered is None else 0.0
    itype = intake_type or ""
    cond = intake_condition or ""
    return [
        cat,
        log_age,
        log_age * log_age,
        age_missing,
        mixed,
        mixed_missing,
        neutered,
        neutered_missing,
        1.0 if itype == "Stray" else 0.0,
        1.0 if itype == "Owner_Surrender" else 0.0,
        1.0 if itype == "Other" else 0.0,
        1.0 if cond == "Normal" else 0.0,
        1.0 if cond == "Injured" else 0.0,
        1.0 if cond == "Sick_or_Medical" else 0.0,
        1.0 if cond == "Other" else 0.0,
        float(week),
    ]


def _tree_leaf(nodes: list[list[float]], values: list[float]) -> float:
    """Walk one compact tree: node = [split_feature (-1 leaf), threshold, left, right, leaf]."""
    index = 0
    guard = 0
    while True:
        node = nodes[index]
        feature = node[0]
        if feature < 0:
            return float(node[4])
        guard += 1
        if guard > 256:  # defensive: malformed artifact
            raise ValueError("care runway tree depth exceeded")
        index = int(node[2]) if values[int(feature)] <= float(node[1]) else int(node[3])


def _softmax(scores: list[float]) -> list[float]:
    peak = max(scores)
    exps = [math.exp(score - peak) for score in scores]
    total = sum(exps)
    return [value / total for value in exps]


def _bundled_artifact() -> dict[str, Any] | None:
    """Cloudflare Python Workers bundle assets as modules, not a filesystem."""
    try:
        from care_runway_artifact import CARE_RUNWAY_MODEL_JSON  # type: ignore[import-not-found]
    except ImportError:
        return None
    try:
        return json.loads(CARE_RUNWAY_MODEL_JSON)
    except json.JSONDecodeError:
        return None


def _quantile_days(cumulative_exit: list[float], quantile: float) -> int:
    """Upper weekly boundary where cumulative exit reaches ``quantile`` (84 days if never)."""
    for week, value in enumerate(cumulative_exit):
        if value >= quantile:
            return 7 * (week + 1)
    return HORIZON_DAYS


class CareRunwayPlanner:
    """Pure-Python scorer for the exported multi-shelter care-runway model."""

    def __init__(self, artifact_path: Path | None = None) -> None:
        self.artifact_path = Path(artifact_path or CARE_RUNWAY_MODEL_PATH)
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
        required = {
            "schema", "trees_by_class", "classes", "feature_order",
            "horizon_weeks", "provenance", "limitations", "planning",
        }
        if not required.issubset(payload):
            self._error = "artifact missing required sections"
            return
        if (payload["schema"] != CARE_RUNWAY_SCHEMA
                or tuple(payload["feature_order"]) != FEATURE_ORDER
                or tuple(payload["classes"]) != CLASS_NAMES
                or int(payload["horizon_weeks"]) != HORIZON_WEEKS):
            self._error = "artifact schema, classes or feature order does not match this runtime"
            return
        self._artifact = payload

    @property
    def available(self) -> bool:
        return self._artifact is not None

    def availability(self) -> dict[str, Any]:
        if self._artifact is None:
            return {"planning_available": False, "reason": self._error,
                    "fallback": FALLBACK_MESSAGE, **care_runway_public_metadata()}
        artifact = self._artifact
        return {
            "planning_available": True,
            "artifact_id": artifact.get("artifact_id"),
            "artifact_schema": artifact["schema"],
            "model_family": artifact.get("model_family"),
            "training_sources": artifact.get("training_sources"),
            "horizon_days": artifact.get("horizon_days", HORIZON_DAYS),
            "limitations": list(artifact.get("limitations", [])),
            **care_runway_public_metadata(),
        }

    def weekly_probabilities(
        self,
        *,
        species: str,
        age_months: float | None,
        is_mixed_breed: bool | None,
        is_neutered: bool | None,
        intake_type: str | None,
        intake_condition: str | None,
    ) -> list[list[float]]:
        """Return 12 weekly class-probability rows (softmax over the tree raw scores)."""
        if self._artifact is None:
            raise RuntimeError(self._error or "care runway artifact unavailable")
        trees = self._artifact["trees_by_class"]
        weekly: list[list[float]] = []
        for week in range(HORIZON_WEEKS):
            values = planning_features(
                species=species, age_months=age_months,
                is_mixed_breed=is_mixed_breed, is_neutered=is_neutered,
                intake_type=intake_type, intake_condition=intake_condition, week=week,
            )
            scores = [
                sum(_tree_leaf(nodes, values) for nodes in class_trees)
                for class_trees in trees
            ]
            weekly.append(_softmax(scores))
        return weekly

    @staticmethod
    def _curves(weekly: list[list[float]]) -> tuple[list[list[float]], list[float]]:
        """Cumulative incidence (12 x 5) and start-of-week survival (12)."""
        cumulative = [[0.0] * 5 for _ in range(HORIZON_WEEKS)]
        survival: list[float] = []
        alive = 1.0
        for week in range(HORIZON_WEEKS):
            survival.append(alive)
            if week:
                cumulative[week] = list(cumulative[week - 1])
            row = weekly[week]
            for cause in range(1, 5):
                cumulative[week][cause] += alive * row[cause]
            alive *= row[0]
        return cumulative, survival

    def score(
        self,
        *,
        species: str | None,
        age_months: float | None,
        is_mixed_breed: bool | None,
        is_neutered: bool | None,
        intake_type: str | None,
        intake_condition: str | None,
        daily_cost_cents: int,
        currency: str,
        scenario: str = "typical",
    ) -> dict[str, Any]:
        """Return a planning estimate record. Never raises for missing inputs."""
        meta = care_runway_public_metadata()
        if self._artifact is None:
            return {"planning_available": False, "abstained": True, "reason": self._error,
                    "fallback": FALLBACK_MESSAGE, **meta}
        if species not in {"Dog", "Cat"}:
            return {
                "planning_available": False, "abstained": True,
                "reason": "species is required for a care-runway planning estimate",
                "fallback": FALLBACK_MESSAGE, **meta,
            }
        if scenario not in SCENARIO_LABELS:
            scenario = "typical"
        cost = int(daily_cost_cents)
        weekly = self.weekly_probabilities(
            species=species, age_months=age_months, is_mixed_breed=is_mixed_breed,
            is_neutered=is_neutered, intake_type=intake_type,
            intake_condition=intake_condition,
        )
        cumulative, survival = self._curves(weekly)
        final = cumulative[-1]
        cumulative_exit = [sum(cumulative[week][1:]) for week in range(HORIZON_WEEKS)]
        expected_days = 7.0 * sum(survival)
        p10 = _quantile_days(cumulative_exit, 0.1)
        p25 = _quantile_days(cumulative_exit, 0.25)
        p50 = _quantile_days(cumulative_exit, 0.5)
        p75 = _quantile_days(cumulative_exit, 0.75)
        p80 = _quantile_days(cumulative_exit, TYPICAL_TARGET_QUANTILE)
        p90 = _quantile_days(cumulative_exit, CONSERVATIVE_TARGET_QUANTILE)

        def money_target(days: int) -> int:
            raw = days * cost
            rounded = int(round(raw / 100.0)) * 100
            return max(100, rounded)

        suggested_days = p90 if scenario == "conservative" else p80
        unknown = [
            name for name, value in (
                ("age_months", age_months),
                ("is_mixed_breed", is_mixed_breed),
                ("is_neutered", is_neutered),
                ("intake_type", intake_type),
                ("intake_condition", intake_condition),
            ) if value is None
        ]
        if not unknown:
            completeness, quality_note = "complete", None
        elif len(unknown) <= 2:
            completeness = "partial"
            quality_note = (
                "Some optional inputs are unknown; missingness changes the estimate materially. "
                "Provide age, intake type and condition where possible, or use the conservative "
                "scenario or an operator override."
            )
        else:
            completeness = "low_information"
            quality_note = (
                "Most optional inputs are unknown. This is a low-information planning estimate: "
                "the model responds strongly to missingness patterns seen in the US training "
                "shelters. Use the conservative scenario or an operator override; do not treat "
                "it as a local prediction."
            )
        return {
            "planning_available": True,
            "abstained": False,
            "artifact_id": self._artifact.get("artifact_id"),
            "model_family": self._artifact.get("model_family"),
            "evidence_type": "estimated",
            "planning_estimate": True,
            "artifact_schema": self._artifact["schema"],
            "input_completeness": completeness,
            "input_quality_note": quality_note,
            "adoption_by_day": {
                "day_7": round(cumulative[0][1], 4),
                "day_28": round(cumulative[3][1], 4),
                "day_56": round(cumulative[7][1], 4),
                "day_84": round(final[1], 4),
            },
            "other_exit_by_84": round(sum(final[2:5]), 4),
            "transfer_other_by_84": round(final[2], 4),
            "return_to_owner_by_84": round(final[3], 4),
            "euthanasia_died_by_84": round(final[4], 4),
            "still_in_care_by_84": round(1.0 - sum(final[1:5]), 4),
            "expected_days": round(expected_days, 2),
            "median_days": p50,
            "p10_days": p10,
            "p25_days": p25,
            "p75_days": p75,
            "p80_days": p80,
            "p90_days": p90,
            "central_interval_80": {
                "lower_days": p10, "upper_days": p90,
                "label": "10th-to-90th percentile predicted days to exit (central 80% interval)",
            },
            "daily_cost_cents": cost,
            "currency": currency,
            "expected_cost_cents": int(round(expected_days * cost)),
            "typical_target_cents": money_target(p80),
            "conservative_target_cents": money_target(p90),
            "suggested_days": suggested_days,
            "suggested_target_cents": money_target(suggested_days),
            "scenario": scenario,
            "scenario_label": SCENARIO_LABELS[scenario],
            "target_is_suggestion_only": True,
            "operator_override_allowed": True,
            "funding_coupling": "none",
            "inputs_used": {
                "species": species, "age_months": age_months,
                "is_mixed_breed": is_mixed_breed, "is_neutered": is_neutered,
                "intake_type": intake_type, "intake_condition": intake_condition,
                "daily_cost_cents": cost, "currency": currency, "scenario": scenario,
            },
            "unknown_inputs": unknown,
            "limitations": list(self._artifact.get("limitations", [])),
            **meta,
        }
