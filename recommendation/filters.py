"""Allergy, sensitivity, and INR budget filtering rules for DermaAI."""

from typing import Any

from database.models import Product
from utils.currency import INR_BUDGET_CEILINGS, format_inr, resolve_price_inr


# Common synonym mappings so allergy matching catches aliases cleanly.
ALLERGEN_SYNONYMS: dict[str, set[str]] = {
    "fragrance": {"fragrance", "parfum", "perfume", "scent", "essential oil", "essential oils"},
    "salicylic acid": {"salicylic acid", "bha", "beta hydroxy acid", "salicylate", "salicylates"},
    "glycolic acid": {"glycolic acid", "aha", "alpha hydroxy acid"},
    "lactic acid": {"lactic acid", "aha", "alpha hydroxy acid"},
    "retinol": {"retinol", "retinoid", "retinoids", "vitamin a"},
    "vitamin c": {"vitamin c", "ascorbic acid", "l-ascorbic acid"},
    "niacinamide": {"niacinamide", "vitamin b3", "nicotinamide"},
    "azelaic acid": {"azelaic acid"},
    "hyaluronic acid": {"hyaluronic acid", "sodium hyaluronate"},
    "ceramides": {"ceramides", "ceramide"},
    "glycerin": {"glycerin", "glycerol"},
}

HARSH_ACTIVES = {"Retinol", "Glycolic Acid", "Salicylic Acid", "Lactic Acid"}


def normalize_terms(terms: list[str] | None) -> set[str]:
    """Expand user-declared allergy/sensitivity terms with known cosmetic aliases."""
    expanded: set[str] = set()
    for raw in terms or []:
        cleaned = str(raw).strip().lower()
        if not cleaned:
            continue
        expanded.add(cleaned)
        for canonical, aliases in ALLERGEN_SYNONYMS.items():
            if cleaned == canonical or cleaned in aliases:
                expanded.update(aliases)
                expanded.add(canonical)
    return expanded


def filter_by_allergies_and_sensitivities(
    products: list[Product],
    allergies: list[str] | None,
    sensitivities: list[str] | None,
    is_sensitive_profile: bool = False,
    has_fluid_filled: bool = False,
) -> tuple[list[Product], list[dict[str, Any]], list[str]]:
    """Strictly exclude products containing declared allergens or unsafe actives.

    Never assumes an ingredient is safe merely because it is widely used.
    """
    allergen_terms = normalize_terms(allergies)
    sensitivity_terms = normalize_terms(sensitivities)

    eligible: list[Product] = []
    excluded: list[dict[str, Any]] = []
    warnings: list[str] = []

    if has_fluid_filled:
        warnings.append(
            "Because visible surface bumps were observed, strong exfoliants and retinoids "
            "(Salicylic Acid, Glycolic Acid, Lactic Acid, Retinol) are excluded in favor of "
            "gentle barrier care. Please consult a qualified dermatologist for fluid-filled lesions."
        )
    if is_sensitive_profile:
        warnings.append(
            "Frequent skin irritation reported: fragrance-containing products and harsh "
            "exfoliating treatments are excluded or deprioritized."
        )

    for prod in products:
        prod_ings = [str(i) for i in (prod.ingredients_json or [])]
        prod_ings_lower = {i.lower() for i in prod_ings}

        # Check explicit allergen matches first (hard exclusion).
        matched_allergens = [
            ing
            for ing in prod_ings
            if ing.lower() in allergen_terms
            or any(term in ing.lower() for term in allergen_terms)
        ]
        if not prod.is_fragrance_free and "fragrance" in allergen_terms:
            if "Fragrance" not in matched_allergens:
                matched_allergens.append("Fragrance")

        if matched_allergens:
            excluded.append(
                {
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "category": prod.category,
                    "reason": (
                        f"Excluded due to declared allergy to: {', '.join(sorted(set(matched_allergens)))}."
                    ),
                }
            )
            continue

        # Check declared ingredient sensitivities.
        matched_sens = [
            ing
            for ing in prod_ings
            if ing.lower() in sensitivity_terms
            or any(term in ing.lower() for term in sensitivity_terms)
        ]
        if not prod.is_fragrance_free and (
            "fragrance" in sensitivity_terms or is_sensitive_profile
        ):
            matched_sens.append("Fragrance")

        if matched_sens:
            excluded.append(
                {
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "category": prod.category,
                    "reason": (
                        f"Excluded due to declared sensitivity / reactive profile: "
                        f"{', '.join(sorted(set(matched_sens)))}."
                    ),
                }
            )
            continue

        # Safety guard: exclude harsh actives on fluid-filled or sensitive skin.
        harsh_found = sorted(prod_ings_lower.intersection({a.lower() for a in HARSH_ACTIVES}))
        if has_fluid_filled and harsh_found:
            excluded.append(
                {
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "category": prod.category,
                    "reason": (
                        f"Excluded active exfoliant/retinoid ({', '.join(harsh_found)}) "
                        "while visible surface bumps are present."
                    ),
                }
            )
            continue

        eligible.append(prod)

    return eligible, excluded, warnings


def resolve_budget_ceiling(
    budget_range: str | None,
    custom_budget_max: float | None = None,
) -> tuple[str, float | None]:
    """Normalize budget options (`Budget`, `Mid-range`, `Premium`, `Custom`) to an INR ceiling."""
    if custom_budget_max is not None and custom_budget_max > 0:
        return "Custom", float(custom_budget_max)

    normalized = (budget_range or "Mid-range").strip().lower()
    if normalized in {"budget", "low"}:
        return "Budget", INR_BUDGET_CEILINGS["budget"]
    if normalized in {"mid-range", "midrange", "mid", "medium"}:
        return "Mid-range", INR_BUDGET_CEILINGS["mid-range"]
    if normalized in {"premium", "high"}:
        return "Premium", None
    if normalized == "custom":
        return "Mid-range", INR_BUDGET_CEILINGS["mid-range"]
    return "Mid-range", INR_BUDGET_CEILINGS["mid-range"]


def filter_by_budget(
    products: list[Product],
    budget_range: str | None,
    custom_budget_max: float | None = None,
) -> tuple[list[Product], list[dict[str, Any]], str, float | None]:
    """Filter allergy-safe products by INR prices without sacrificing safety."""
    label, ceiling = resolve_budget_ceiling(budget_range, custom_budget_max)
    if ceiling is None:
        return products, [], label, None

    within_budget: list[Product] = []
    excluded_budget: list[dict[str, Any]] = []

    for prod in products:
        prod_inr = resolve_price_inr(
            price_inr=prod.price_inr,
            price_usd=prod.price_usd,
            original_currency=prod.original_currency,
        ) or 0.0
        if prod_inr <= ceiling:
            within_budget.append(prod)
        else:
            excluded_budget.append(
                {
                    "product_id": prod.id,
                    "product_name": prod.name,
                    "category": prod.category,
                    "reason": (
                        f"Excluded by {label} budget filter "
                        f"(price {format_inr(prod_inr)} > limit {format_inr(ceiling)})."
                    ),
                }
            )

    return within_budget, excluded_budget, label, ceiling
