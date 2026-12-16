"""Hybrid rule-based skincare recommendation engine for DermaAI."""

from typing import Any

from sqlalchemy.orm import Session

from database.crud import (
    list_ingredients,
    list_products,
    save_generated_recommendations,
)
from database.models import Ingredient, Product, SkinAnalysis, User, UserPreference
from recommendation.catalog import seed_catalog
from recommendation.filters import (
    HARSH_ACTIVES,
    filter_by_allergies_and_sensitivities,
    filter_by_budget,
)
from recommendation.questionnaire import (
    estimate_skin_profile,
    map_scin_observations_to_cosmetic_focus,
)
from utils.currency import format_inr, resolve_price_inr


CATEGORY_ORDER = ["Cleanser", "Moisturizer", "Sunscreen", "Serum", "Night Treatment"]
_INDIAN_BRANDS = {"minimalist", "the derma co", "re'equil", "dot & key", "plum"}


def _is_skin_type_compatible(product: Product, skin_type: str) -> bool:
    """Return True if a product is formulated for `skin_type` or universal gentle use."""
    suitable_types = list(product.suitable_skin_types_json or [])
    if skin_type == "Uncertain":
        return True
    return skin_type in suitable_types or "Uncertain" in suitable_types


def _score_product(
    product: Product,
    skin_type: str,
    cosmetic_focus: list[str],
    preferred_categories: list[str],
    is_sensitive: bool,
    ingredient_map: dict[str, Ingredient],
) -> tuple[float, list[str], list[str]]:
    """Deterministically score a safe product on a bounded [0.0, 1.0] scale."""
    score = 0.0
    reasons: list[str] = []

    suitable_types = list(product.suitable_skin_types_json or [])
    if skin_type in suitable_types:
        score += 0.30
        reasons.append(f"Formulated for {skin_type} skin profiles")
    elif "Uncertain" in suitable_types or "Normal" in suitable_types:
        score += 0.18
        reasons.append("Balanced gentle formulation across skin types")
    else:
        score += 0.04

    target_concerns = set(product.target_concerns_json or [])
    matched_concerns = [c for c in cosmetic_focus if c in target_concerns]
    if cosmetic_focus:
        if matched_concerns:
            concern_ratio = min(1.0, len(matched_concerns) / max(1, len(cosmetic_focus)))
            score += 0.35 * (0.45 + 0.55 * concern_ratio)
            reasons.append(f"Addresses cosmetic focus: {', '.join(matched_concerns)}")
        elif "flat" in target_concerns or "sensitivity" in target_concerns:
            score += 0.12
    else:
        # No skin scan yet: reward daily barrier/hydration support cleanly.
        if target_concerns.intersection({"flat", "sensitivity", "dryness", "darkening"}):
            score += 0.24
            reasons.append("Supports everyday skin barrier and hydration balance")

    prod_ings = list(product.ingredients_json or [])
    matched_ings: list[str] = []
    for ing_name in prod_ings:
        ing_obj = ingredient_map.get(ing_name)
        if ing_obj is None:
            continue
        ing_concerns = set(ing_obj.compatible_concerns_json or [])
        if cosmetic_focus and ing_concerns.intersection(cosmetic_focus):
            matched_ings.append(ing_name)

    if cosmetic_focus:
        if matched_ings:
            score += 0.20 * min(1.0, len(matched_ings) / 2.0)
            reasons.append(f"Key matched ingredients: {', '.join(matched_ings)}")
    else:
        gentle_core = [
            i for i in prod_ings if i in {"Ceramides", "Niacinamide", "Hyaluronic Acid", "Glycerin", "Panthenol", "Zinc Oxide"}
        ]
        if gentle_core:
            score += 0.15 * min(1.0, len(gentle_core) / 2.0)
            reasons.append(f"Barrier-supporting ingredients: {', '.join(gentle_core[:3])}")

    if any(cat.lower() == product.category.lower() for cat in preferred_categories):
        score += 0.05
        reasons.append("Matches your preferred product category")

    if product.category == "Sunscreen" and (product.spf_rating or 0) >= 30:
        score += 0.05
        reasons.append(f"Broad-spectrum SPF {product.spf_rating} daytime UV protection")

    price_inr = resolve_price_inr(
        price_inr=product.price_inr,
        price_usd=product.price_usd,
        original_currency=product.original_currency,
    ) or 0.0
    # Prioritize affordable Indian-market options gently within budget.
    affordability = max(0.0, 1.0 - (price_inr / 1800.0))
    indian_bonus = 0.03 if product.brand.strip().lower() in _INDIAN_BRANDS else 0.0
    score += (0.05 * affordability) + indian_bonus

    if is_sensitive and any(ing in HARSH_ACTIVES for ing in prod_ings):
        score -= 0.20
        reasons.append("Lower priority because exfoliating acids/retinoids may tingle sensitive skin")

    bounded = round(max(0.0, min(1.0, score)), 4)
    return bounded, reasons, matched_ings


def generate_personalized_recommendations(
    db: Session,
    user: User,
    latest_analysis: SkinAnalysis | None,
    preferences: UserPreference | None,
    budget_override: str | None = None,
    custom_budget_max_override: float | None = None,
    allergies_override: list[str] | None = None,
    sensitivities_override: list[str] | None = None,
    top_k_per_category: int = 2,
    persist: bool = True,
) -> dict[str, Any]:
    """Run the end-to-end hybrid recommendation pipeline for `user`."""
    seed_catalog(db)

    all_products = list_products(db)
    all_ingredients = list_ingredients(db)
    ingredient_map = {ing.name: ing for ing in all_ingredients}

    # 1. Interpret questionnaire & skin profile
    questionnaire = dict(preferences.questionnaire_json or {}) if preferences else {}
    fallback_skin = preferences.skin_type_estimate if preferences else "Uncertain"
    profile_info = estimate_skin_profile(questionnaire, fallback_skin_type=fallback_skin)
    skin_type = profile_info["skin_type_estimate"]
    is_sensitive = profile_info["is_sensitive"]

    # 2. Read actual skin analysis observations (if an analysis exists)
    concern_dicts = (
        [
            {
                "concern_name": c.concern_name,
                "probability": c.probability,
                "is_detected": c.is_detected,
            }
            for c in latest_analysis.concerns
        ]
        if latest_analysis
        else []
    )
    focus_info = map_scin_observations_to_cosmetic_focus(concern_dicts)

    # 3. Allergy & sensitivity exclusion (hard constraint, never overridden by budget)
    allergies = allergies_override if allergies_override is not None else (
        list(preferences.allergies_json or []) if preferences else []
    )
    sensitivities = sensitivities_override if sensitivities_override is not None else (
        list(preferences.sensitivities_json or []) if preferences else []
    )
    allergy_safe, excluded_allergy, safety_warnings = filter_by_allergies_and_sensitivities(
        all_products,
        allergies=allergies,
        sensitivities=sensitivities,
        is_sensitive_profile=is_sensitive,
        has_fluid_filled=focus_info["has_fluid_filled_caution"],
    )

    # 4. INR Budget filtering on allergy-safe products
    budget_choice = budget_override or (preferences.budget_range if preferences else "Mid-range")
    custom_max = (
        custom_budget_max_override
        if custom_budget_max_override is not None
        else (preferences.custom_budget_max if preferences else None)
    )
    budget_safe, excluded_budget, budget_label, budget_ceiling = filter_by_budget(
        allergy_safe, budget_range=budget_choice, custom_budget_max=custom_max
    )

    # 5. Deterministic scoring and skin-type-aware ranking per category
    preferred_categories = (
        list(preferences.preferred_categories_json or []) if preferences else []
    )
    scored_items: list[dict[str, Any]] = []
    for prod in budget_safe:
        score, reasons, matched_ings = _score_product(
            product=prod,
            skin_type=skin_type,
            cosmetic_focus=focus_info["cosmetic_focus"],
            preferred_categories=preferred_categories,
            is_sensitive=is_sensitive,
            ingredient_map=ingredient_map,
        )
        price_inr = resolve_price_inr(
            price_inr=prod.price_inr,
            price_usd=prod.price_usd,
            original_currency=prod.original_currency,
        ) or 0.0
        routine_hint = "evening" if prod.category == "Night Treatment" else (
            "morning" if prod.category == "Sunscreen" else "morning_and_evening"
        )
        scored_items.append(
            {
                "product_id": prod.id,
                "category": prod.category,
                "title": prod.name,
                "brand": prod.brand,
                "price_usd": prod.price_usd,
                "price_inr": price_inr,
                "original_currency": prod.original_currency,
                "price_tier": prod.price_tier,
                "estimated_price_range": f"{format_inr(price_inr)} ({prod.price_tier})",
                "product_size": prod.product_size,
                "rating": prod.rating,
                "product_url": prod.product_url,
                "image_url": prod.image_url,
                "ingredients": list(prod.ingredients_json or []),
                "matched_ingredients": matched_ings,
                "suitable_skin_types": list(prod.suitable_skin_types_json or []),
                "usage_instructions": prod.usage_instructions,
                "is_sample_catalog": prod.is_sample_catalog,
                "routine_type": routine_hint,
                "score": score,
                "rationale": "; ".join(reasons) + ". Individual skin suitability varies; patch-test new products.",
                "_skin_compatible": _is_skin_type_compatible(prod, skin_type),
            }
        )

    # Select top-k per category prioritizing skin-type-compatible products (avoid unsuitable matches).
    ranked_recommendations: list[dict[str, Any]] = []
    for cat in CATEGORY_ORDER:
        cat_items = [item for item in scored_items if item["category"] == cat]
        compatible_items = [item for item in cat_items if item["_skin_compatible"]]
        pool = compatible_items if compatible_items else cat_items
        pool.sort(key=lambda x: (-x["score"], x["price_inr"]))
        for item in pool[:top_k_per_category]:
            item.pop("_skin_compatible", None)
            ranked_recommendations.append(item)

    all_excluded = excluded_allergy + excluded_budget
    if persist and ranked_recommendations:
        save_generated_recommendations(
            db=db,
            user_id=user.id,
            analysis_id=latest_analysis.id if latest_analysis else None,
            items=ranked_recommendations,
            excluded_summary=all_excluded,
        )

    # Collect matched ingredient educational profiles
    matched_ing_names: list[str] = []
    for item in ranked_recommendations:
        for ing_name in item["matched_ingredients"]:
            if ing_name not in matched_ing_names:
                matched_ing_names.append(ing_name)

    matched_ingredient_details = [
        {
            "name": ingredient_map[name].name,
            "purpose": ingredient_map[name].purpose,
            "benefits": ingredient_map[name].benefits,
            "cautions": ingredient_map[name].cautions,
        }
        for name in matched_ing_names
        if name in ingredient_map
    ]

    safety_notices = list(safety_warnings) + [
        "Cosmetic guidance only: DermaAI does not diagnose skin diseases or prescribe medication.",
        "Individual product suitability varies; patch-test new leave-on formulas before full-face use.",
        "Consult a qualified dermatologist for persistent, painful, bleeding, or worsening skin concerns.",
    ]

    return {
        "user_id": user.id,
        "analysis_id": latest_analysis.id if latest_analysis else None,
        "skin_profile": profile_info,
        "scin_focus": focus_info,
        "budget_applied": {
            "label": budget_label,
            "max_price_inr": budget_ceiling,
            "currency": "INR",
        },
        "allergies_applied": allergies,
        "sensitivities_applied": sensitivities,
        "recommendations": ranked_recommendations,
        "matched_ingredients": matched_ingredient_details,
        "excluded_products": all_excluded,
        "safety_notices": safety_notices,
    }
