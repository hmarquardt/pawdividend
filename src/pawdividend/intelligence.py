"""Deterministic, reviewable rules for synthetic intake and welfare assessment."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

WELFARE_CATEGORY_BASE_WEIGHTS: dict[str, float] = {
    "emergency_surgery": 0.90,
    "medical_treatment": 0.78,
    "rehabilitation": 0.68,
    "vaccination_preventive": 0.52,
    "nutrition_shelter": 0.45,
    "shared_facility": 0.42,
}

URGENCY_BONUS: dict[str, float] = {
    "critical": 0.10,
    "high": 0.06,
    "medium": 0.02,
    "routine": 0.0,
}


class IntelligenceService:
    """Evaluate intake completeness, portrait quality and documented welfare for the sandbox."""

    def estimate_photo_quality(self, image_path: Path | None) -> dict[str, Any]:
        if image_path is None:
            return {"rule_score": None, "has_photo": False}
        try:
            image_handle = Image.open(image_path)
        except FileNotFoundError:
            # Phase 2F: runtimes without a filesystem (Cloudflare Python Workers) bundle
            # assets as modules; the selected synthetic portrait cannot be decoded here.
            return {"rule_score": None, "has_photo": True,
                    "photo_note": "portrait not decodable in this runtime"}
        with image_handle as image:
            width, height = image.size
            if image.format != "PNG" or width * height > 4_000_000 or min(width, height) < 2:
                raise ValueError("Unsupported synthetic portrait.")
            gray = np.asarray(image.convert("L"), dtype=np.float32)
        brightness = float(gray.mean() / 255)
        contrast = float(gray.std() / 128)
        sharpness = float(np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean())
        score = (
            26 + 18 * min(1, min(width, height) / 400)
            + 14 * min(1.2, contrast) + 12 * min(1.2, sharpness / 18)
            - 25.2 * abs(brightness - 0.52)
        )
        return {
            "rule_score": round(max(0, min(100, score)), 2),
            "has_photo": True, "width": width, "height": height,
            "brightness": round(brightness, 3), "contrast": round(contrast, 3),
            "sharpness": round(sharpness, 2),
        }

    def evaluate_documented_welfare_need(
        self,
        *,
        expense_category: str,
        target_cents: int,
        urgency_tier: str,
        has_supporting_doc: bool,
        sterilized_or_vaccinated: bool = False,
    ) -> dict[str, Any]:
        """Score documented welfare urgency cleanly; responsible rescue care NEVER incurs a penalty."""
        base = WELFARE_CATEGORY_BASE_WEIGHTS.get(expense_category, 0.45)
        bonus = URGENCY_BONUS.get(urgency_tier, 0.0)
        doc_adj = 0.03 if has_supporting_doc else -0.08
        # Responsible medical care flag explicitly never subtracts from score (non-negative transparency check)
        _care_note = (
            "Preventive care documented (no statistical penalty applied)"
            if sterilized_or_vaccinated
            else "Standard need assessment"
        )
        welfare_score = max(0.15, min(0.99, base + bonus + doc_adj))
        return {
            "documented_welfare_need_score": round(float(welfare_score), 4),
            "has_supporting_doc": bool(has_supporting_doc),
            "responsible_care_penalty_applied": 0.0,
            "care_assessment_note": _care_note,
            "human_review_required": True,
        }

    def score_profile_and_need(
        self,
        *,
        species: str | None,
        age_months: float | None,
        is_mixed_breed: bool | None,
        is_stray_intake: bool | None = None,
        image_path: Path | None = None,
        expense_category: str = "medical_treatment",
        target_cents: int = 25_000,
        urgency_tier: str = "medium",
        has_supporting_doc: bool = True,
        sterilized_or_vaccinated: bool = True,
    ) -> dict[str, Any]:
        """Describe available synthetic inputs without using them to infer adoption probability."""
        photo = self.estimate_photo_quality(image_path)
        missing = [key for key, absent in {
            "species": not species, "age_months": age_months is None,
            "breed_classification": is_mixed_breed is None,
            "stray_intake": is_stray_intake is None,
            "portrait_photo": not photo["has_photo"],
            "supporting_documentation": not has_supporting_doc,
        }.items() if absent]
        return {
            "evidence_type": "synthetic",
            "photo_quality": photo,
            "documented_welfare_need": self.evaluate_documented_welfare_need(
                expense_category=expense_category, target_cents=target_cents,
                urgency_tier=urgency_tier, has_supporting_doc=has_supporting_doc,
                sterilized_or_vaccinated=sterilized_or_vaccinated,
            ),
            "uncertainty_and_missingness": {
                "missing_fields": missing, "fallback_used": bool(missing), "human_review_required": True,
            },
        }
