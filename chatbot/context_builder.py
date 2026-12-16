"""User-scoped context builder for personalized DermaAI Assistant replies.

Retrieves ONLY the authenticated user's actual SQLite records:
- Profile & preferences (skin profile estimate, questionnaire, budget, allergies)
- Latest ML skin analysis translated into plain-language observations (no raw ML keys)
- Saved recommendations and AM/PM routine steps
- Allergy-filtered database product catalog & curated ingredient facts
"""

import json
import re
from typing import Any

from sqlalchemy.orm import Session

from chatbot.safety import sanitize_user_facing_ml_terms
from database.crud import (
    get_skin_analysis_by_id,
    get_skin_analysis_history,
    get_user_recommendations,
    get_user_routines,
    list_ingredients,
    list_products,
)
from database.models import Product, User
from recommendation.catalog import seed_catalog
from recommendation.filters import resolve_budget_ceiling
from recommendation.questionnaire import estimate_skin_profile
from utils.currency import (
    format_budget_label,
    format_inr,
    normalize_price_range_label,
    resolve_price_inr,
)


_ATTRIBUTE_DISPLAY_MAP: dict[str, tuple[str, str]] = {
    "textures_raised_or_bumpy": (
        "Raised Skin Texture",
        "Noticeable raised spots, small bumps, or uneven surface texture.",
    ),
    "raised_or_bumpy": (
        "Raised Skin Texture",
        "Noticeable raised spots, small bumps, or uneven surface texture.",
    ),
    "textures_rough_or_flaky": (
        "Rough or Dry Texture",
        "Dry patches, mild flakiness, or a rougher surface feel.",
    ),
    "rough_or_flaky": (
        "Rough or Dry Texture",
        "Dry patches, mild flakiness, or a rougher surface feel.",
    ),
    "textures_flat": (
        "Smooth Skin Texture",
        "Even, smooth surface areas without raised bumps or flaking.",
    ),
    "flat": (
        "Smooth Skin Texture",
        "Even, smooth surface areas without raised bumps or flaking.",
    ),
    "textures_fluid_filled": (
        "Visible Surface Bumps",
        "Localized surface bumps that benefit from gentle, non-irritating care.",
    ),
    "fluid_filled": (
        "Visible Surface Bumps",
        "Localized surface bumps that benefit from gentle, non-irritating care.",
    ),
    "symptom_darkening": (
        "Skin Tone Darkening",
        "Areas with deeper tone, post-blemish marks, or uneven pigmentation.",
    ),
    "color_darkening": (
        "Skin Tone Darkening",
        "Areas with deeper tone, post-blemish marks, or uneven pigmentation.",
    ),
    "darkening": (
        "Skin Tone Darkening",
        "Areas with deeper tone, post-blemish marks, or uneven pigmentation.",
    ),
    "symptoms_itchy": (
        "Redness & Sensitivity",
        "Surface redness or signs of skin sensitivity.",
    ),
    "sensitivity": (
        "Redness & Sensitivity",
        "Surface redness or signs of skin sensitivity.",
    ),
    "oiliness": ("Surface Oiliness", "Excess midday shine or sebum buildup."),
    "uneven_tone": ("Uneven Skin Tone", "Localized tone variation across facial zones."),
    "uneven_texture": ("Uneven Skin Texture", "Areas with varied surface smoothness."),
    "dryness": ("Surface Dryness", "Tight or moisture-depleted outer skin patches."),
    "tightness": ("Skin Tightness", "Dry tightness commonly felt after cleansing."),
    "congestion": ("Pore Congestion", "Clogged pores in oil-prone areas."),
    "redness": ("Surface Redness", "Visible redness or reactive facial zones."),
}


def _friendly_attribute(key: str) -> tuple[str, str]:
    cleaned = key.strip().lower()
    if cleaned in _ATTRIBUTE_DISPLAY_MAP:
        return _ATTRIBUTE_DISPLAY_MAP[cleaned]
    return key.replace("_", " ").title(), ""


def _product_conflicts_with_allergies(product: Product, allergies: list[str]) -> bool:
    """Return True if a catalog product contains any declared user allergy."""
    if not allergies:
        return False
    norm_allergies = [a.strip().lower() for a in allergies if a and a.strip()]
    ing_blob = " ".join(str(i).lower() for i in (product.ingredients_json or []))
    name_lower = product.name.lower()

    for allergen in norm_allergies:
        if allergen in {"fragrance", "perfume", "parfum"} and not product.is_fragrance_free:
            return True
        if re.search(rf"\b{re.escape(allergen)}\b", ing_blob) or re.search(
            rf"\b{re.escape(allergen)}\b", name_lower
        ):
            return True
    return False


def _format_clean_analysis_summary(analysis: Any) -> str:
    """Build a plain-language summary of an analysis without internal ML labels."""
    concerns = list(analysis.concerns or [])
    if not concerns:
        return sanitize_user_facing_ml_terms(str(analysis.summary_text or ""))

    elevated = [
        _friendly_attribute(c.concern_name)[0]
        for c in concerns
        if c.is_detected and c.concern_name != "textures_flat"
    ]
    has_smooth = any(
        c.is_detected and c.concern_name == "textures_flat" for c in concerns
    )
    if elevated and has_smooth:
        return f"Focus areas noted: {', '.join(elevated)}. Smooth surface areas were also observed."
    if elevated:
        return f"Focus areas noted: {', '.join(elevated)}."
    if has_smooth:
        return "Balanced surface readings with predominantly Smooth Skin Texture."
    return "All observable surface texture and tone readings are within balanced ranges."


def build_user_skincare_context(
    db: Session,
    user: User,
    user_message: str = "",
    analysis_id: int | None = None,
) -> dict[str, Any]:
    """Assemble structured, strictly user-scoped skincare context from SQLite."""
    seed_catalog(db)

    prefs = user.preferences
    questionnaire = dict(prefs.questionnaire_json or {}) if prefs else {}
    fallback_skin = prefs.skin_type_estimate if prefs else "Uncertain"
    skin_profile = estimate_skin_profile(questionnaire, fallback_skin_type=fallback_skin)
    user_allergies = list(prefs.allergies_json or []) if prefs else []

    # Fetch requested or latest skin analysis owned by this user.
    analysis = None
    if analysis_id is not None:
        analysis = get_skin_analysis_by_id(db, analysis_id=analysis_id, user_id=user.id)
    else:
        history = get_skin_analysis_history(db, user.id)
        analysis = history[0] if history else None

    analysis_summary: dict[str, Any] | None = None
    if analysis is not None:
        observations = []
        for c in analysis.concerns:
            label, meaning = _friendly_attribute(c.concern_name)
            if c.concern_name == "textures_flat":
                status = "Even surface" if c.is_detected else "Moderate"
            else:
                status = "Needs attention" if c.is_detected else "Balanced"
            observations.append(
                {
                    "area": label,
                    "level_percent": int(round(float(c.probability) * 100)),
                    "status": status,
                    "meaning": meaning,
                }
            )

        analysis_summary = {
            "analysis_id": analysis.id,
            "created_at": analysis.created_at.isoformat(),
            "summary": _format_clean_analysis_summary(analysis),
            "observations": observations,
            "scope_notes": [
                "Photo check-in estimates 5 observable surface texture and tone areas only.",
                "Does not determine oily/dry/combination skin type, acne severity, blackheads, pores, or wrinkles.",
            ],
        }

    # Fetch recent recommendations & routines owned by this user.
    recs = get_user_recommendations(db, user.id)[:6]
    rec_items = []
    for r in recs:
        r_inr, r_price_label = normalize_price_range_label(
            r.estimated_price_range, price_inr=float(getattr(r, "price_inr", 0.0) or 0.0)
        )
        rec_items.append(
            {
                "category": r.category,
                "title": r.title,
                "brand": r.brand or "",
                "ingredients": list(r.ingredients_json or []),
                "price_inr": r_inr if r_inr > 0 else None,
                "price_display": format_inr(r_inr) if r_inr > 0 else r_price_label,
                "size": getattr(r, "product_size", "") or "",
                "rating": getattr(r, "rating", None),
                "rationale": sanitize_user_facing_ml_terms(r.rationale),
            }
        )

    routines = get_user_routines(db, user.id)
    am_steps = [
        {
            "step": s.step_order,
            "category": s.category,
            "product_name": s.product_name,
            "brand": s.brand or "",
            "price_display": format_inr(
                resolve_price_inr(
                    price_inr=getattr(s, "price_inr", 0.0),
                    price_usd=s.price_usd,
                    original_currency=getattr(s, "original_currency", "INR"),
                ) or 0.0
            ),
            "ingredients": list(s.ingredients_json or []),
            "compatibility_notes": sanitize_user_facing_ml_terms(s.compatibility_notes),
        }
        for s in routines
        if s.routine_type == "morning"
    ]
    pm_steps = [
        {
            "step": s.step_order,
            "category": s.category,
            "product_name": s.product_name,
            "brand": s.brand or "",
            "price_display": format_inr(
                resolve_price_inr(
                    price_inr=getattr(s, "price_inr", 0.0),
                    price_usd=s.price_usd,
                    original_currency=getattr(s, "original_currency", "INR"),
                ) or 0.0
            ),
            "ingredients": list(s.ingredients_json or []),
            "compatibility_notes": sanitize_user_facing_ml_terms(s.compatibility_notes),
        }
        for s in routines
        if s.routine_type == "evening"
    ]

    budget_range_val = prefs.budget_range if prefs else "Mid-range"
    custom_budget_val = prefs.custom_budget_max if prefs else None
    budget_label, budget_ceiling_inr = resolve_budget_ceiling(budget_range_val, custom_budget_val)

    # Allergy-filtered product catalog from SQLite so the assistant only recommends real DB products.
    all_products = list_products(db)
    safe_catalog_products = []
    for p in all_products:
        if _product_conflicts_with_allergies(p, user_allergies):
            continue
        p_inr = resolve_price_inr(
            price_inr=p.price_inr,
            price_usd=p.price_usd,
            original_currency=p.original_currency,
        ) or 0.0
        within_budget = True if budget_ceiling_inr is None else (p_inr <= budget_ceiling_inr)
        safe_catalog_products.append(
            {
                "name": p.name,
                "brand": p.brand,
                "category": p.category,
                "price_inr": p_inr,
                "price_display": format_inr(p_inr),
                "currency": "INR",
                "price_tier": p.price_tier,
                "within_saved_budget": within_budget,
                "size": p.product_size,
                "rating": p.rating,
                "suitable_skin_types": list(p.suitable_skin_types_json or []),
                "helps_with": [_friendly_attribute(t)[0] for t in (p.target_concerns_json or [])],
                "key_ingredients": list(p.ingredients_json or []),
                "usage": p.usage_instructions,
                "product_url": p.product_url,
            }
        )
    # Sort within-budget and skin-type-compatible products first.
    est_skin = skin_profile["skin_type_estimate"]
    safe_catalog_products.sort(
        key=lambda item: (
            not item["within_saved_budget"],
            est_skin not in item["suitable_skin_types"],
            item["price_inr"],
        )
    )

    # Match curated ingredient facts mentioned in the user's message + compact catalog ingredient overview.
    msg_lower = user_message.lower()
    all_ingredients = list_ingredients(db)
    matched_ingredients = [
        {
            "name": ing.name,
            "purpose": ing.purpose,
            "benefits": ing.benefits,
            "cautions": ing.cautions,
            "usage_info": ing.usage_info,
            "avoid_combinations": list(ing.avoid_combinations_json or []),
        }
        for ing in all_ingredients
        if ing.name.lower() in msg_lower
    ]
    catalog_ingredients_overview = [
        {
            "name": ing.name,
            "purpose": ing.purpose,
            "best_for": [_friendly_attribute(c)[0] for c in (ing.compatible_concerns_json or [])],
            "avoid_combinations": list(ing.avoid_combinations_json or []),
        }
        for ing in all_ingredients
    ]

    return {
        "user": {
            "username": user.username,
            "full_name": user.full_name or user.username,
        },
        "preferences": {
            "skin_type_estimate": prefs.skin_type_estimate if prefs else "Uncertain",
            "questionnaire_rationale": skin_profile["rationale"],
            "is_sensitive": skin_profile["is_sensitive"],
            "budget_range": budget_label,
            "budget_description": format_budget_label(budget_range_val, custom_budget_val),
            "budget_limit_inr": budget_ceiling_inr,
            "custom_budget_max_inr": custom_budget_val,
            "currency": "INR",
            "allergies": user_allergies,
            "sensitivities": list(prefs.sensitivities_json or []) if prefs else [],
            "preferred_routine_complexity": (
                prefs.preferred_routine_complexity if prefs else "simple"
            ),
        },
        "latest_skin_analysis": analysis_summary,
        "recommended_products": rec_items,
        "routines": {
            "morning": am_steps,
            "evening": pm_steps,
        },
        "available_catalog_products": safe_catalog_products,
        "matched_catalog_ingredients": matched_ingredients,
        "catalog_ingredients_overview": catalog_ingredients_overview,
    }


def format_context_for_llm(
    context: dict[str, Any],
    conversation_mode: str = "skincare",
) -> str:
    """Serialize user context appropriately for the active conversation mode."""
    user_info = context.get("user") or {}
    display_name = user_info.get("full_name") or user_info.get("username") or "User"

    if conversation_mode == "greeting":
        return (
            "CONVERSATION MODE: GREETING / CASUAL PLEASANTRY.\n"
            f"User name: {display_name}.\n"
            "Reply warmly and briefly (1-2 sentences). Do NOT mention skincare profiles, missing scans, "
            "product lists, or safety disclaimers."
        )

    if conversation_mode == "general":
        return (
            "CONVERSATION MODE: GENERAL KNOWLEDGE / UNRELATED QUESTION.\n"
            f"User name: {display_name}.\n"
            "Answer the user's question directly and accurately in plain, concise language. "
            "Do NOT force the answer back to skincare, do NOT bring up skin scans or products, "
            "and do NOT include skincare disclaimers."
        )

    notes: list[str] = []
    if context["latest_skin_analysis"] is None:
        notes.append("latest_skin_analysis is UNAVAILABLE (user has not completed an image scan yet).")
    if not context["recommended_products"]:
        notes.append("recommended_products is empty (user has not generated personalized recommendations yet).")
    if not context["routines"]["morning"] and not context["routines"]["evening"]:
        notes.append("AM/PM routines are not generated yet.")

    header = (
        "CONVERSATION MODE: SKINCARE & PERSONAL GUIDANCE.\n"
        "Use only the details relevant to the user's current question. "
        "Only recommend products that appear in `recommended_products`, `routines`, or `available_catalog_products`.\n"
        "USER SKINCARE CONTEXT (GROUND TRUTH FROM DATABASE — DO NOT FABRICATE MISSING ITEMS):"
    )
    notes_block = ("\nStatus notes: " + " ".join(notes)) if notes else ""
    return f"{header}{notes_block}\n```json\n{json.dumps(context, indent=2)}\n```"
