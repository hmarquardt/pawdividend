"""Care runway and fundraising-target planner — pure-Python scoring (planning estimate only).

Phase 6C uncertainty handling: low-information profiles abstain from an actionable
ML-generated target and offer a manual budgeting alternative; partially complete profiles
are screened for material sensitivity to missing inputs and require manual target selection
when alternatives materially change the recommendation; quantiles not reached within the
84-day horizon are reported as not reached (never as an exit at day 84).

The module is deliberately separate from :mod:`pawdividend.intelligence` (documented welfare
rules) and :mod:`pawdividend.advisory` so that a planning estimate can never influence
eligibility, priority, ranking, matching or funding. Operators supply the daily care cost
and can edit or override any target.
"""

from __future__ import annotations

import itertools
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
SENSITIVITY_RELATIVE_SPAN_THRESHOLD = 0.20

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
    "typical": "Typical planning buffer — 80th-percentile days to exit",
    "conservative": "Conservative planning buffer — 90th-percentile days to exit",
}

INTERPRETATION_NOTES = (
    "Expected days in care are restricted to the modelled 84-day horizon; durations beyond day 84 are right-censored and not estimated.",
    "Quantile day estimates are upper weekly boundaries. A quantile not reached within 84 days is reported as not reached, not as an exit at day 84.",
    "Shelter exit is not the same as the end of all care obligations: a transfer may continue care at another organisation.",
    "The model estimates duration from intake. It is not remaining care time for an animal already in care, because that has not been modelled or validated.",
    "Unknown inputs are not silently imputed: missingness is encoded explicitly. The sensitivity check is a robustness test over plausible values, not an imputation.",
)

ALTERNATIVE_VALUES: dict[str, tuple[Any, ...]] = {
    "age_months": (6.0, 24.0, 72.0),
    "is_mixed_breed": (True, False),
    "is_neutered": (True, False),
    "intake_type": ("Stray", "Owner_Surrender", "Other"),
    "intake_condition": ("Normal", "Injured", "Sick_or_Medical"),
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
        "horizon_note": (
            "The model horizon is 84 days. Expected days and quantile day estimates describe "
            "the modelled 84-day window only; durations beyond day 84 are right-censored."
        ),
        "target": (
            "weekly competing-risks probabilities of adoption, transfer/other exit, "
            "return to owner and euthanasia/died, over an 84-day horizon from intake"
        ),
        "probability_semantics": (
            "The central 80% interval is the 10th-to-90th percentile range of predicted days "
            "to exit (its coverage is the share of observed durations inside it). The "
            "80th-percentile fundraising buffer is a different statistic: the share of "
            "observed durations at or below the 80th-percentile day estimate. Neither is a "
            "guarantee of fundraising coverage. In validation, observed durations were "
            "right-censored at day 84 and unreached quantiles were counted at the horizon "
            "cap, so quantile coverage and pinball loss describe the restricted 0-84 day "
            "horizon only."
        ),
        "uncertainty_handling": (
            "Low-information profiles abstain from recommending an ML-generated target and "
            "offer manual budgeting (operator-selected care days x daily cost). Partially "
            "complete profiles are screened for material sensitivity to missing inputs; when "
            "plausible alternatives change the typical or conservative target by more than "
            f"{int(round(SENSITIVITY_RELATIVE_SPAN_THRESHOLD * 100))}% (or an alternative "
            "quantile is not reached within 84 days), manual target selection is required."
        ),
        "interpretation_notes": list(INTERPRETATION_NOTES),
        "not_for": list(NOT_FOR),
        "funding_coupling": "none",
        "operator_override": (
            "Any suggested target is a starting planning estimate only. Operators can edit, "
            "replace or ignore it before submitting a funding need."
        ),
        "cross_jurisdiction": (
            "For new jurisdictions (including Malaysia) this is an explicitly labelled planning "
            "estimate from US shelter data: supply inputs, or use manual budgeting / an operator "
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


def _quantile_days(cumulative_exit: list[float], quantile: float) -> tuple[int | None, bool]:
    """Return (upper weekly boundary, reached_within_horizon).

    When the cumulative exit incidence does not reach ``quantile`` inside the 12-week
    horizon the quantile is *not reached*: the day estimate is ``None`` and must never be
    presented as an exit at day 84.
    """
    for week, value in enumerate(cumulative_exit):
        if value >= quantile:
            return 7 * (week + 1), True
    return None, False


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

    def _summarise(self, weekly: list[list[float]]) -> dict[str, Any]:
        cumulative, survival = self._curves(weekly)
        cumulative_exit = [sum(cumulative[week][1:]) for week in range(HORIZON_WEEKS)]
        quantiles = {
            tau: _quantile_days(cumulative_exit, tau)
            for tau in (0.10, 0.25, 0.50, 0.75, 0.80, 0.90)
        }
        return {
            "cumulative": cumulative,
            "survival": survival,
            "final": cumulative[-1],
            "cumulative_exit": cumulative_exit,
            "expected_days": 7.0 * sum(survival),
            "q": quantiles,
        }

    @staticmethod
    def _money(days: int | None, daily_cost_cents: int) -> int | None:
        if days is None:
            return None
        rounded = int(round(days * daily_cost_cents / 100.0)) * 100
        return max(100, rounded)

    def _sensitivity(
        self,
        *,
        species: str,
        base_kwargs: dict[str, Any],
        unknown: list[str],
        daily_cost_cents: int,
    ) -> dict[str, Any]:
        """Screen plausible alternative values for missing inputs (robustness, not imputation)."""
        rows: list[dict[str, Any]] = []

        def evaluate(kwargs: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
            summary = self._summarise(self.weekly_probabilities(species=species, **kwargs))
            p80, reached80 = summary["q"][TYPICAL_TARGET_QUANTILE]
            p90, reached90 = summary["q"][CONSERVATIVE_TARGET_QUANTILE]
            return {
                "alternative_values": values,
                "p80_days": p80, "p80_reached_within_horizon": reached80,
                "p90_days": p90, "p90_reached_within_horizon": reached90,
                "typical_target_cents": self._money(p80, daily_cost_cents),
                "conservative_target_cents": self._money(p90, daily_cost_cents),
            }

        rows.append(evaluate(base_kwargs, {name: None for name in unknown}))
        for combo in itertools.product(*(ALTERNATIVE_VALUES[name] for name in unknown)):
            kwargs = dict(base_kwargs)
            kwargs.update(dict(zip(unknown, combo)))
            rows.append(evaluate(kwargs, dict(zip(unknown, combo))))

        def spread(values: list[int | None]) -> dict[str, Any]:
            numeric = [value for value in values if value is not None]
            if not numeric:
                return {"min": None, "max": None, "midpoint": None, "relative_span": None,
                        "unreached_alternatives": True}
            low, high = min(numeric), max(numeric)
            midpoint = (low + high) / 2.0
            return {
                "min": low, "max": high, "midpoint": int(round(midpoint)),
                "relative_span": round((high - low) / midpoint, 3) if midpoint > 0 else None,
                "unreached_alternatives": any(value is None for value in values),
            }

        typical = spread([row["typical_target_cents"] for row in rows])
        conservative = spread([row["conservative_target_cents"] for row in rows])
        any_unreached = bool(typical["unreached_alternatives"] or conservative["unreached_alternatives"])
        material = bool(
            any_unreached
            or (typical["relative_span"] or 0.0) > SENSITIVITY_RELATIVE_SPAN_THRESHOLD
            or (conservative["relative_span"] or 0.0) > SENSITIVITY_RELATIVE_SPAN_THRESHOLD
        )
        return {
            "missing_inputs": list(unknown),
            "scenarios_considered": len(rows),
            "alternatives": rows,
            "typical_target_cents": typical,
            "conservative_target_cents": conservative,
            "any_quantile_unreached": any_unreached,
            "relative_span_threshold": SENSITIVITY_RELATIVE_SPAN_THRESHOLD,
            "material": material,
            "method": (
                "Plausible alternative values are enumerated for the missing inputs, alongside the "
                "as-reported unknown encoding. This is a sensitivity/robustness check, not an imputation, "
                "and the alternative values are not stored or used as the animal's characteristics."
            ),
        }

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
        manual_care_days: int | None = None,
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
        summary = self._summarise(weekly)
        cumulative = summary["cumulative"]
        final = summary["final"]
        expected_days = summary["expected_days"]
        quantiles = summary["q"]
        p10, p10_reached = quantiles[0.10]
        p25, p25_reached = quantiles[0.25]
        p50, p50_reached = quantiles[0.50]
        p75, p75_reached = quantiles[0.75]
        p80, p80_reached = quantiles[TYPICAL_TARGET_QUANTILE]
        p90, p90_reached = quantiles[CONSERVATIVE_TARGET_QUANTILE]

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
                "Some optional inputs are unknown. The planner checks sensitivity to plausible "
                "alternative values; if that changes the recommendation materially, manual target "
                "selection is required. Unknown inputs are not silently imputed."
            )
        else:
            completeness = "low_information"
            quality_note = (
                "Most optional inputs are unknown. The planner abstains from recommending an "
                "ML-generated fundraising target for this profile; use the manual budgeting "
                "alternative (operator-selected care days x daily cost) or supply more inputs."
            )

        base_kwargs = {
            "age_months": age_months, "is_mixed_breed": is_mixed_breed,
            "is_neutered": is_neutered, "intake_type": intake_type,
            "intake_condition": intake_condition,
        }
        sensitivity: dict[str, Any] | None = None
        target_decision = "recommended"
        abstained_from_target = False
        abstention_reason: str | None = None
        if completeness == "low_information":
            target_decision = "manual_required"
            abstained_from_target = True
            abstention_reason = (
                "Low-information profile: too many optional inputs are unknown for an actionable "
                "ML-generated fundraising target. Use the manual budgeting alternative "
                "(operator-selected care days x daily cost) or supply more inputs."
            )
        elif completeness == "partial":
            sensitivity = self._sensitivity(
                species=species, base_kwargs=base_kwargs, unknown=unknown,
                daily_cost_cents=cost,
            )
            if sensitivity["material"]:
                target_decision = "manual_required"
                abstained_from_target = True
                abstention_reason = (
                    "Sensitivity to missing inputs is material: plausible alternative values change "
                    "the typical or conservative target by more than "
                    f"{int(round(SENSITIVITY_RELATIVE_SPAN_THRESHOLD * 100))}% "
                    "(or an alternative quantile is not reached within 84 days). Supply the missing "
                    "inputs or select a target manually with the manual budgeting alternative."
                )

        suggested_days: int | None = None
        suggested_target: int | None = None
        if not abstained_from_target:
            selected_days = p90 if scenario == "conservative" else p80
            selected_reached = p90_reached if scenario == "conservative" else p80_reached
            if selected_days is None or not selected_reached:
                target_decision = "manual_required"
                abstained_from_target = True
                abstention_reason = (
                    "The selected planning quantile is not reached within the modelled 84-day "
                    "horizon. No day-84 exit estimate is reported; select a target manually or "
                    "switch scenario if the other quantile is reached."
                )
            else:
                suggested_days = selected_days
                suggested_target = self._money(selected_days, cost)

        typical_target = None if abstained_from_target else self._money(p80, cost)
        conservative_target = None if abstained_from_target else self._money(p90, cost)
        manual_days = int(manual_care_days) if manual_care_days is not None else None
        manual_target = manual_days * cost if manual_days is not None else None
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
            "target_decision": target_decision,
            "abstained_from_target": abstained_from_target,
            "abstention_reason": abstention_reason,
            "sensitivity": sensitivity,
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
            "expected_days_horizon_days": HORIZON_DAYS,
            "expected_days_restricted_to_horizon": True,
            "expected_days_note": (
                "Expected days in care within the 84-day horizon (restricted mean survival time); "
                "durations beyond day 84 are right-censored and not estimated."
            ),
            "quantiles": {
                "p10": {"days": p10, "reached_within_horizon": p10_reached},
                "p25": {"days": p25, "reached_within_horizon": p25_reached},
                "p50": {"days": p50, "reached_within_horizon": p50_reached},
                "p75": {"days": p75, "reached_within_horizon": p75_reached},
                "p80": {"days": p80, "reached_within_horizon": p80_reached},
                "p90": {"days": p90, "reached_within_horizon": p90_reached},
            },
            "median_days": p50,
            "p10_days": p10,
            "p25_days": p25,
            "p75_days": p75,
            "p80_days": p80,
            "p90_days": p90,
            "central_interval_80": {
                "lower_days": p10, "lower_reached_within_horizon": p10_reached,
                "upper_days": p90, "upper_reached_within_horizon": p90_reached,
                "label": (
                    "10th-to-90th percentile predicted days to exit (central 80% interval; "
                    "restricted to the 84-day horizon)"
                ),
            },
            "daily_cost_cents": cost,
            "currency": currency,
            "daily_cost_is_operator_supplied": True,
            "expected_cost_cents": int(round(expected_days * cost)),
            "expected_cost_is_model_days_times_operator_cost": True,
            "typical_target_cents": typical_target,
            "conservative_target_cents": conservative_target,
            "suggested_days": suggested_days,
            "suggested_target_cents": suggested_target,
            "scenario": scenario,
            "scenario_label": SCENARIO_LABELS[scenario],
            "target_is_suggestion_only": True,
            "operator_override_allowed": True,
            "funding_coupling": "none",
            "manual_budgeting": {
                "description": (
                    "Manual budgeting alternative: multiply an operator-selected care period by the "
                    "operator-supplied daily cost. No model estimate is used."
                ),
                "daily_cost_cents": cost,
                "currency": currency,
                "operator_selected_days": manual_days,
                "target_cents": manual_target,
                "formula": "operator-selected care days x daily cost",
            },
            "interpretation_notes": list(self._artifact.get("limitations", [])) + list(INTERPRETATION_NOTES),
            "inputs_used": {
                "species": species, "age_months": age_months,
                "is_mixed_breed": is_mixed_breed, "is_neutered": is_neutered,
                "intake_type": intake_type, "intake_condition": intake_condition,
                "daily_cost_cents": cost, "currency": currency, "scenario": scenario,
                "manual_care_days": manual_days,
            },
            "unknown_inputs": unknown,
            "limitations": list(self._artifact.get("limitations", [])),
            **meta,
        }
