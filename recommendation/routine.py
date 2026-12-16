"""Personalized AM and PM skincare routine generator with compatibility checks."""

from typing import Any

from sqlalchemy.orm import Session

from database.crud import replace_user_routines
from database.models import SkinAnalysis, User, UserPreference
from recommendation.engine import generate_personalized_recommendations


def _pick_best_for_category(
    recs: list[dict[str, Any]],
    category: str,
    avoid_ingredients: set[str] | None = None,
) -> dict[str, Any] | None:
    """Pick the highest-scoring product in `category` avoiding incompatible actives."""
    avoid = {a.lower() for a in (avoid_ingredients or set())}
    candidates = [r for r in recs if r["category"] == category]
    candidates.sort(key=lambda x: (-x["score"], x.get("price_inr", x.get("price_usd", 0.0))))

    for item in candidates:
        ings = {i.lower() for i in item.get("ingredients", [])}
        if not ings.intersection(avoid):
            return item
    return None


def _has_active_ingredient(item: dict[str, Any], targets: set[str]) -> bool:
    ings = {i.lower() for i in item.get("ingredients", [])}
    return bool(ings.intersection({t.lower() for t in targets}))


def _build_step_dict(
    routine_type: str,
    step_order: int,
    category: str,
    item: dict[str, Any],
    explanation: str,
    compat_note: str,
) -> dict[str, Any]:
    return {
        "routine_type": routine_type,
        "step_order": step_order,
        "product_id": item["product_id"],
        "category": category,
        "product_name": item["title"],
        "brand": item["brand"],
        "ingredients": item["ingredients"],
        "price_usd": item["price_usd"],
        "price_inr": item.get("price_inr", 0.0),
        "original_currency": item.get("original_currency", "INR"),
        "product_size": item.get("product_size", ""),
        "product_url": item.get("product_url", ""),
        "image_url": item.get("image_url", ""),
        "explanation": explanation,
        "compatibility_notes": compat_note,
    }


def generate_am_pm_routines(
    db: Session,
    user: User,
    latest_analysis: SkinAnalysis | None,
    preferences: UserPreference | None,
    complexity: str | None = None,
    persist: bool = True,
) -> dict[str, Any]:
    """Generate and persist safe, non-excessive AM and PM skincare routines."""
    rec_bundle = generate_personalized_recommendations(
        db=db,
        user=user,
        latest_analysis=latest_analysis,
        preferences=preferences,
        top_k_per_category=5,
        persist=False,
    )
    recs = rec_bundle["recommendations"]
    routine_complexity = (
        complexity
        or (preferences.preferred_routine_complexity if preferences else "simple")
    ).strip().lower()
    is_sensitive = bool(rec_bundle["skin_profile"]["is_sensitive"])
    has_fluid_filled = bool(rec_bundle["scin_focus"]["has_fluid_filled_caution"])

    morning_steps: list[dict[str, Any]] = []
    evening_steps: list[dict[str, Any]] = []
    compatibility_checks: list[str] = []

    # --- MORNING ROUTINE: Cleanser -> (Optional Safe Serum) -> Moisturizer -> SPF 30+ ---
    am_cleanser = _pick_best_for_category(
        recs, "Cleanser", avoid_ingredients={"Salicylic Acid", "Glycolic Acid", "Lactic Acid"}
    ) or _pick_best_for_category(recs, "Cleanser")
    if am_cleanser:
        morning_steps.append(
            _build_step_dict(
                "morning",
                len(morning_steps) + 1,
                "Cleanser",
                am_cleanser,
                f"Step 1 (Cleanse): Gently removes overnight oil without stripping. {am_cleanser['rationale']}",
                "Gentle non-exfoliating morning cleanse.",
            )
        )

    if routine_complexity != "simple":
        am_serum = _pick_best_for_category(
            recs,
            "Serum",
            avoid_ingredients={"Retinol", "Glycolic Acid", "Lactic Acid", "Salicylic Acid"},
        )
        if am_serum:
            morning_steps.append(
                _build_step_dict(
                    "morning",
                    len(morning_steps) + 1,
                    "Serum",
                    am_serum,
                    f"Step 2 (Hydrate / Protect): Lightweight daytime serum. {am_serum['rationale']}",
                    "AM-safe serum (no photosensitizing retinoids or AHA/BHA acids).",
                )
            )
            compatibility_checks.append(
                "Morning routine excludes Retinol and AHA/BHA exfoliants to avoid daytime UV sensitivity."
            )

    am_moisturizer = _pick_best_for_category(recs, "Moisturizer")
    if am_moisturizer:
        morning_steps.append(
            _build_step_dict(
                "morning",
                len(morning_steps) + 1,
                "Moisturizer",
                am_moisturizer,
                f"Hydrate & Support Barrier: {am_moisturizer['rationale']}",
                "Layers smoothly beneath morning sunscreen.",
            )
        )

    am_spf = _pick_best_for_category(recs, "Sunscreen")
    if am_spf:
        morning_steps.append(
            _build_step_dict(
                "morning",
                len(morning_steps) + 1,
                "Sunscreen",
                am_spf,
                f"Daily Broad-Spectrum UV Protection: {am_spf['rationale']}",
                "Final morning step; reapply every 2 hours during sun exposure.",
            )
        )

    # --- EVENING ROUTINE: Gentle Cleanser -> Suitable Treatment (if safe) -> Moisturizer ---
    pm_cleanser = _pick_best_for_category(recs, "Cleanser")
    if pm_cleanser:
        evening_steps.append(
            _build_step_dict(
                "evening",
                len(evening_steps) + 1,
                "Cleanser",
                pm_cleanser,
                f"Step 1 (Evening Cleanse): Removes sunscreen and surface debris gently. {pm_cleanser['rationale']}",
                "Single gentle cleanse avoids over-washing.",
            )
        )

    if has_fluid_filled or is_sensitive:
        pm_treatment = _pick_best_for_category(
            recs,
            "Serum",
            avoid_ingredients={"Retinol", "Glycolic Acid", "Lactic Acid", "Salicylic Acid", "Vitamin C"},
        ) or _pick_best_for_category(
            recs,
            "Night Treatment",
            avoid_ingredients={"Retinol", "Glycolic Acid", "Lactic Acid", "Salicylic Acid"},
        )
        compatibility_checks.append(
            "Selected gentle non-exfoliating evening care due to sensitivity or visible surface bumps caution."
        )
    else:
        pm_treatment = _pick_best_for_category(recs, "Night Treatment") or _pick_best_for_category(
            recs, "Serum", avoid_ingredients={"Vitamin C"}
        )

    if pm_treatment:
        if _has_active_ingredient(pm_treatment, {"Retinol"}):
            compat_note = "Use 2-3 nights/week only; do NOT combine with AHA/BHA acids or Vitamin C on the same night."
            compatibility_checks.append(compat_note)
        elif _has_active_ingredient(pm_treatment, {"Glycolic Acid", "Lactic Acid", "Salicylic Acid"}):
            compat_note = "Use 1-3 nights/week only; do NOT layer with Retinol or other exfoliating acids."
            compatibility_checks.append(compat_note)
        else:
            compat_note = "Gentle nightly treatment compatible with barrier moisturizer."

        evening_steps.append(
            _build_step_dict(
                "evening",
                len(evening_steps) + 1,
                pm_treatment["category"],
                pm_treatment,
                f"Targeted Evening Step: {pm_treatment['rationale']}",
                compat_note,
            )
        )

    pm_moisturizer = _pick_best_for_category(recs, "Moisturizer")
    if pm_moisturizer:
        evening_steps.append(
            _build_step_dict(
                "evening",
                len(evening_steps) + 1,
                "Moisturizer",
                pm_moisturizer,
                f"Overnight Barrier Hydration: {pm_moisturizer['rationale']}",
                "Buffers active treatments and reduces overnight moisture loss.",
            )
        )

    all_steps = morning_steps + evening_steps
    saved_items = []
    if persist and all_steps:
        saved_models = replace_user_routines(
            db=db,
            user_id=user.id,
            analysis_id=latest_analysis.id if latest_analysis else None,
            routine_rows=all_steps,
        )
        saved_items = [
            {
                "id": row.id,
                "routine_type": row.routine_type,
                "step_order": row.step_order,
                "category": row.category,
                "product_id": row.product_id,
                "product_name": row.product_name,
                "brand": row.brand,
                "ingredients": list(row.ingredients_json or []),
                "price_usd": row.price_usd,
                "price_inr": row.price_inr,
                "original_currency": row.original_currency,
                "product_size": row.product_size,
                "product_url": row.product_url,
                "image_url": row.image_url,
                "explanation": row.explanation,
                "compatibility_notes": row.compatibility_notes,
                "is_custom_modified": row.is_custom_modified,
            }
            for row in saved_models
        ]
    else:
        saved_items = all_steps

    return {
        "user_id": user.id,
        "analysis_id": latest_analysis.id if latest_analysis else None,
        "complexity": routine_complexity,
        "morning_routine": [s for s in saved_items if s["routine_type"] == "morning"],
        "evening_routine": [s for s in saved_items if s["routine_type"] == "evening"],
        "compatibility_checks": compatibility_checks,
        "excluded_products": rec_bundle["excluded_products"],
        "safety_notices": rec_bundle["safety_notices"],
    }
