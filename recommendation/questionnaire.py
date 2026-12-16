"""Skin profile questionnaire interpreter and SCIN observation mapper.

Important scientific guardrails:
- Skin type (`Oily`, `Dry`, `Normal`, `Combination`, `Uncertain`) is estimated
  strictly from the user's self-reported questionnaire answers, NEVER from
  SCIN facial photos alone.
- SCIN model outputs represent observable texture/darkening attributes from the
  dataset (`textures_raised_or_bumpy`, `textures_rough_or_flaky`, `textures_flat`,
  `textures_fluid_filled`, `symptom_darkening`) and are mapped only to gentle
  cosmetic focus areas—never to medical diagnoses or acne/oiliness claims.
"""

from typing import Any


QUESTIONNAIRE_QUESTIONS: list[dict[str, str]] = [
    {
        "key": "oily_day",
        "question": "Does your face become oily during the day?",
    },
    {
        "key": "tight_after_wash",
        "question": "Does your skin feel tight after washing?",
    },
    {
        "key": "dry_cheeks",
        "question": "Do you experience dryness around your cheeks?",
    },
    {
        "key": "oily_tzone",
        "question": "Does your forehead and nose become oily?",
    },
    {
        "key": "frequent_irritation",
        "question": "Does your skin frequently feel irritated?",
    },
]


def _is_yes(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"yes", "true", "1", "often", "always"}


def estimate_skin_profile(
    questionnaire: dict[str, Any] | None,
    fallback_skin_type: str = "Uncertain",
) -> dict[str, Any]:
    """Estimate a cosmetic skin profile from the 5-question user questionnaire."""
    q = questionnaire or {}
    answered = [k for k in ("oily_day", "tight_after_wash", "dry_cheeks", "oily_tzone") if k in q]

    is_sensitive = _is_yes(q.get("frequent_irritation", False))

    if not answered:
        estimated = fallback_skin_type or "Uncertain"
        rationale = (
            f"Using saved skin profile '{estimated}' (complete the 5-question "
            "skin questionnaire for a more tailored estimate)."
        )
    else:
        oily_day = _is_yes(q.get("oily_day", False))
        oily_tzone = _is_yes(q.get("oily_tzone", False))
        tight_wash = _is_yes(q.get("tight_after_wash", False))
        dry_cheeks = _is_yes(q.get("dry_cheeks", False))

        oil_signals = int(oily_day) + int(oily_tzone)
        dry_signals = int(tight_wash) + int(dry_cheeks)

        if oily_tzone and dry_cheeks and not (oily_day and tight_wash):
            estimated = "Combination"
        elif oil_signals >= 1 and dry_signals >= 1:
            estimated = "Combination"
        elif oil_signals >= 1:
            estimated = "Oily"
        elif dry_signals >= 1:
            estimated = "Dry"
        else:
            estimated = "Normal"

        rationale = (
            f"Estimated '{estimated}' skin profile from self-reported questionnaire "
            f"(oiliness signals={oil_signals}, dryness signals={dry_signals}, "
            f"irritation_reported={is_sensitive})."
        )

    return {
        "skin_type_estimate": estimated,
        "is_sensitive": is_sensitive,
        "rationale": rationale,
    }


def map_scin_observations_to_cosmetic_focus(
    detected_concerns: list[dict[str, Any]],
) -> dict[str, Any]:
    """Map detected SCIN attributes into safe cosmetic care priorities.

    Never claims acne, blackheads, pores, wrinkles, oily skin, or disease.
    """
    detected_names = {
        str(c["concern_name"]) for c in detected_concerns if bool(c.get("is_detected"))
    }

    cosmetic_focus: list[str] = []
    focus_explanations: list[str] = []
    has_fluid_filled_caution = False

    if "textures_raised_or_bumpy" in detected_names:
        cosmetic_focus.append("raised_or_bumpy")
        focus_explanations.append(
            "Observed `textures_raised_or_bumpy` attribute: prioritizing gentle, "
            "non-comedogenic soothing care (such as Niacinamide or Azelaic Acid)."
        )

    if "textures_rough_or_flaky" in detected_names:
        cosmetic_focus.append("rough_or_flaky")
        focus_explanations.append(
            "Observed `textures_rough_or_flaky` attribute: prioritizing barrier-supporting "
            "hydrators (Ceramides, Glycerin, Hyaluronic Acid, Panthenol)."
        )

    if "symptom_darkening" in detected_names:
        cosmetic_focus.append("darkening")
        focus_explanations.append(
            "Observed `symptom_darkening` attribute: prioritizing broad-spectrum SPF 30+ "
            "and gentle tone-evening ingredients (Niacinamide, Azelaic Acid, Vitamin C)."
        )

    if "textures_flat" in detected_names:
        cosmetic_focus.append("flat")
        focus_explanations.append(
            "Observed `textures_flat` attribute: maintaining balanced hydration and daily UV protection."
        )

    if "textures_fluid_filled" in detected_names:
        cosmetic_focus.append("fluid_filled")
        has_fluid_filled_caution = True
        focus_explanations.append(
            "Observed `textures_fluid_filled` attribute: restricting recommendations to "
            "ultra-gentle, fragrance-free barrier care and recommending evaluation by a "
            "qualified dermatologist rather than exfoliating acids or retinol."
        )

    if not cosmetic_focus:
        cosmetic_focus.append("flat")
        focus_explanations.append(
            "No elevated SCIN texture or darkening attributes crossed threshold; focusing on "
            "gentle foundational cleansing, hydration, and daily SPF protection."
        )

    return {
        "detected_scin_attributes": sorted(detected_names),
        "cosmetic_focus": cosmetic_focus,
        "focus_explanations": focus_explanations,
        "has_fluid_filled_caution": has_fluid_filled_caution,
    }
