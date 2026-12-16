"""Curated cosmetic ingredient and genuine Indian branded skincare product catalog for DermaAI.

All products represent real, commercially available skincare formulations sold in India
with verified INR pricing, product sizes, key ingredients, and official brand links.
"""

from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from database.models import (
    Ingredient,
    Product,
    ProductIngredient,
    Recommendation,
    RoutineItem,
)
from utils.currency import (
    convert_inr_to_usd,
    format_inr,
    normalize_match_score,
)


CURATED_INGREDIENTS: list[dict[str, Any]] = [
    {
        "name": "Niacinamide",
        "purpose": "Barrier support, visible oil balance, and tone-evening vitamin B3",
        "description": (
            "A water-soluble form of vitamin B3 widely used in gentle cosmetic serums "
            "and moisturizers to support skin barrier ceramides and improve uneven tone."
        ),
        "benefits": "Supports skin barrier lipids, visibly calms redness, and helps balance surface oiliness.",
        "cautions": "High concentrations (10%+) can cause mild flushing or stinging in very reactive skin; 2-5% is well tolerated.",
        "usage_info": "Suitable for morning and/or evening leave-on products (2%-5% ideal for daily use).",
        "compatible_concerns": ["raised_or_bumpy", "rough_or_flaky", "darkening", "oiliness", "uneven_tone"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": ["Avoid layering high-strength pure L-Ascorbic Acid in the same step if irritation occurs."],
    },
    {
        "name": "Hyaluronic Acid",
        "purpose": "Lightweight humectant hydration",
        "description": (
            "A moisture-binding polysaccharide naturally found in skin that draws water "
            "into the outer stratum corneum without heavy oils."
        ),
        "benefits": "Plumps surface dryness, softens rough/flaky texture, and layers cleanly under sunscreen.",
        "cautions": "Apply to slightly damp skin and seal with moisturizer in dry climates so it does not feel tight.",
        "usage_info": "Safe for AM and PM daily use across almost all skin profiles.",
        "compatible_concerns": ["rough_or_flaky", "dryness", "tightness", "flat"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": [],
    },
    {
        "name": "Salicylic Acid",
        "purpose": "Oil-soluble BHA gentle surface exfoliant",
        "description": (
            "A beta-hydroxy acid (BHA) that dissolves in surface sebum to gently unclog "
            "congested pores and smooth bumpy skin texture."
        ),
        "benefits": "Helps clear excess oil buildup and smooth uneven, bumpy cosmetic skin texture.",
        "cautions": "May cause dryness, peeling, or irritation—especially on dry, flaky, or compromised skin barriers. Do not use if allergic to salicylates.",
        "usage_info": "Use 2-3 evenings per week or in rinse-off cleansers; wear broad-spectrum SPF daily.",
        "compatible_concerns": ["raised_or_bumpy", "oiliness", "congestion"],
        "skin_compatibility": ["Oily", "Combination"],
        "avoid_combinations": ["Retinol", "Glycolic Acid", "Lactic Acid"],
    },
    {
        "name": "Retinol",
        "purpose": "Evening vitamin A derivative for surface renewal",
        "description": (
            "A cosmetic retinoid that encourages surface skin turnover over weeks of "
            "consistent evening use to refine uneven texture and visible discoloration."
        ),
        "benefits": "Supports smoother skin texture and gradually improves the look of uneven tone.",
        "cautions": "Frequently causes dryness, redness, or peeling at first; avoid during pregnancy/nursing and avoid on irritated or broken skin.",
        "usage_info": "Evening only (PM), 2-3 nights per week initially with moisturizer; mandatory morning SPF 30+.",
        "compatible_concerns": ["darkening", "uneven_texture", "raised_or_bumpy"],
        "skin_compatibility": ["Oily", "Normal", "Combination"],
        "avoid_combinations": ["Salicylic Acid", "Glycolic Acid", "Lactic Acid", "Vitamin C"],
    },
    {
        "name": "Vitamin C",
        "purpose": "Antioxidant brightening and daytime environmental defense",
        "description": (
            "L-Ascorbic Acid or gentler derivatives (such as Ethyl Ascorbic Acid) "
            "used to visibly brighten dull or darkened patches and complement sunscreen."
        ),
        "benefits": "Visibly brightens uneven tone/darkening and provides antioxidant protection in the morning.",
        "cautions": "Low-pH Vitamin C serums can sting sensitive or flaky skin.",
        "usage_info": "Typically applied in the morning before moisturizer and SPF 30+ sunscreen.",
        "compatible_concerns": ["darkening", "uneven_tone", "flat"],
        "skin_compatibility": ["Normal", "Combination", "Oily", "Dry"],
        "avoid_combinations": ["Retinol", "Glycolic Acid", "Lactic Acid"],
    },
    {
        "name": "Ceramides",
        "purpose": "Skin-identical lipid barrier repair",
        "description": (
            "Waxy lipid molecules naturally making up ~50% of the outer skin barrier that "
            "prevent transepidermal water loss and calm sensitized skin."
        ),
        "benefits": "Restores comfort to rough, flaky, tight, or irritated skin and strengthens barrier resilience.",
        "cautions": "Rarely irritating; rich cream bases may feel heavy on very oily skin if over-applied.",
        "usage_info": "Ideal in AM and PM cleansers, moisturizers, and night recovery creams.",
        "compatible_concerns": ["rough_or_flaky", "fluid_filled", "dryness", "sensitivity", "raised_or_bumpy"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": [],
    },
    {
        "name": "Glycerin",
        "purpose": "Classic soothing humectant",
        "description": (
            "A gentle, time-tested humectant that attracts moisture into the skin barrier "
            "with minimal risk of irritation."
        ),
        "benefits": "Hydrates effectively without clogging pores and buffers harsh cleansers.",
        "cautions": "Very low irritation potential; pure undiluted glycerin should always be formulated in water-based products.",
        "usage_info": "Safe for daily AM and PM use in cleansers, serums, and moisturizers.",
        "compatible_concerns": ["rough_or_flaky", "fluid_filled", "dryness", "sensitivity", "flat"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": [],
    },
    {
        "name": "Azelaic Acid",
        "purpose": "Gentle tone-evening and redness-calming dicarboxylic acid",
        "description": (
            "A mild, well-tolerated acid used in cosmetic skincare to soothe visible redness, "
            "calm bumpy texture, and fade uneven dark marks."
        ),
        "benefits": "Helps calm redness/bumps and gently brightens dark spots without strong exfoliating sting.",
        "cautions": "Mild tingling can occur initially; patch-test on sensitive skin.",
        "usage_info": "Suitable for AM or PM use; pair with daily moisturizer and broad-spectrum SPF.",
        "compatible_concerns": ["darkening", "raised_or_bumpy", "redness", "uneven_tone"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": ["Glycolic Acid", "Salicylic Acid"],
    },
    {
        "name": "Glycolic Acid",
        "purpose": "Small-molecule AHA surface exfoliant",
        "description": (
            "An alpha-hydroxy acid derived from sugarcane that loosens dead surface cells "
            "to smooth rough texture and brighten uneven pigmentation."
        ),
        "benefits": "Smooths dullness and supports more even-looking skin tone.",
        "cautions": "Can sting or over-exfoliate dry, sensitive, or compromised skin; increases sun sensitivity.",
        "usage_info": "Evening only (1-2 times weekly); avoid layering with Retinol or other acids; wear SPF 30+.",
        "compatible_concerns": ["darkening", "rough_or_flaky", "uneven_tone"],
        "skin_compatibility": ["Oily", "Normal", "Combination"],
        "avoid_combinations": ["Retinol", "Salicylic Acid", "Lactic Acid", "Vitamin C"],
    },
    {
        "name": "Lactic Acid",
        "purpose": "Humectant-rich gentle AHA exfoliant",
        "description": (
            "A larger-molecule alpha-hydroxy acid that gently exfoliates while also drawing "
            "light moisture into the skin surface."
        ),
        "benefits": "Softens flaky patches and gently brightens uneven tone with less sting than glycolic acid.",
        "cautions": "Still increases sun sensitivity and can irritate broken or very reactive skin.",
        "usage_info": "Evening only (1-3 times weekly); always follow with moisturizer and morning SPF 30+.",
        "compatible_concerns": ["rough_or_flaky", "darkening", "dryness"],
        "skin_compatibility": ["Dry", "Normal", "Combination"],
        "avoid_combinations": ["Retinol", "Salicylic Acid", "Glycolic Acid", "Vitamin C"],
    },
    {
        "name": "Panthenol",
        "purpose": "Provitamin B5 soothing humectant",
        "description": "Calms dry, stressed, or sensitive skin while supporting hydration.",
        "benefits": "Reduces visible dryness and supports comfortable barrier recovery.",
        "cautions": "Generally very well tolerated.",
        "usage_info": "Safe for AM and PM daily barrier care.",
        "compatible_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "raised_or_bumpy"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": [],
    },
    {
        "name": "Zinc Oxide",
        "purpose": "Broad-spectrum mineral UV filter and skin protectant",
        "description": "Physical mineral sunscreen filter providing gentle UVA/UVB protection.",
        "benefits": "Protects against UV darkening and suits sensitive or reactive skin.",
        "cautions": "May leave a slight white cast depending on formulation.",
        "usage_info": "Morning final step (SPF 30+ or SPF 50); reapply every 2 hours in direct sun.",
        "compatible_concerns": ["darkening", "sensitivity", "raised_or_bumpy", "rough_or_flaky", "flat"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": [],
    },
    {
        "name": "Squalane",
        "purpose": "Lightweight non-comedogenic emollient",
        "description": "Stable plant-derived lipid that softens dry skin without heaviness.",
        "benefits": "Locks in moisture gently without clogging pores.",
        "cautions": "Low irritation potential.",
        "usage_info": "AM/PM moisturizer support.",
        "compatible_concerns": ["rough_or_flaky", "dryness", "flat"],
        "skin_compatibility": ["Oily", "Dry", "Normal", "Combination", "Uncertain"],
        "avoid_combinations": [],
    },
    {
        "name": "Fragrance",
        "purpose": "Aromatic scent additive (common contact allergen)",
        "description": "Synthetic or natural aromatic compounds added purely for scent.",
        "benefits": "Sensory scent only; offers no skin barrier benefit.",
        "cautions": "Frequent trigger for allergic contact dermatitis and stinging on sensitive skin.",
        "usage_info": "Avoid if you have fragrance allergy, redness, or reactive skin.",
        "compatible_concerns": [],
        "skin_compatibility": ["Normal"],
        "avoid_combinations": [],
    },
]


CURATED_PRODUCTS: list[dict[str, Any]] = [
    # --- CLEANSERS ---
    {
        "name": "Minimalist 2% Salicylic Acid + LHA Face Cleanser",
        "brand": "Minimalist",
        "category": "Cleanser",
        "price_inr": 299.0,
        "price_tier": "Budget",
        "product_size": "100 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/salicylic-acid-lha-2-cleanser",
        "image_url": "products/minimalist_salicylic_cleanser.jpg",
        "suitable_skin_types": ["Oily", "Combination"],
        "target_concerns": ["raised_or_bumpy", "oiliness", "congestion"],
        "ingredients": ["Salicylic Acid", "Glycerin", "Panthenol"],
        "usage_instructions": "Massage gently onto wet face for 30-60 seconds AM/PM and rinse with lukewarm water.",
        "notes": "Sulfate-free and fragrance-free BHA cleanser formulated for oily and congested skin.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Minimalist Aquaporin Booster 5% Cleanser",
        "brand": "Minimalist",
        "category": "Cleanser",
        "price_inr": 299.0,
        "price_tier": "Budget",
        "product_size": "100 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/aquaporin-booster-5-cleanser",
        "image_url": "products/minimalist_aquaporin_cleanser.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "dryness", "sensitivity", "flat"],
        "ingredients": ["Hyaluronic Acid", "Glycerin", "Panthenol"],
        "usage_instructions": "Use AM and PM on damp skin; rinse thoroughly without harsh scrubbing.",
        "notes": "Hydrating non-drying daily cleanser with Hyaluronic Acid and Panthenol.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Cetaphil Gentle Skin Cleanser",
        "brand": "Cetaphil",
        "category": "Cleanser",
        "price_inr": 399.0,
        "price_tier": "Budget",
        "product_size": "125 ml",
        "rating": 4.5,
        "product_url": "https://www.cetaphil.in/p/gentle-skin-cleanser",
        "image_url": "products/cetaphil_gentle_cleanser.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "flat"],
        "ingredients": ["Glycerin", "Niacinamide", "Panthenol"],
        "usage_instructions": "Apply a gentle layer to damp skin AM and PM, massage softly, and rinse.",
        "notes": "Dermatologist-trusted soap-free and fragrance-free barrier cleanser.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Simple Kind to Skin Refreshing Facial Wash",
        "brand": "Simple",
        "category": "Cleanser",
        "price_inr": 450.0,
        "price_tier": "Budget",
        "product_size": "150 ml",
        "rating": 4.5,
        "product_url": "https://www.simpleskincare.in/products/simple-kind-to-skin-refreshing-facial-wash-150ml",
        "image_url": "products/simple_refreshing_wash.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal", "Uncertain"],
        "target_concerns": ["raised_or_bumpy", "sensitivity", "flat"],
        "ingredients": ["Glycerin", "Panthenol"],
        "usage_instructions": "Lather a small amount with water AM/PM, massage gently, and rinse clean.",
        "notes": "100% soap-free, artificial-perfume-free everyday gel wash.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "CeraVe Foaming Cleanser",
        "brand": "CeraVe",
        "category": "Cleanser",
        "price_inr": 559.0,
        "price_tier": "Mid-range",
        "product_size": "88 ml",
        "rating": 4.4,
        "product_url": "https://www.ceraveindia.com",
        "image_url": "products/cerave_foaming_cleanser.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal"],
        "target_concerns": ["raised_or_bumpy", "oiliness", "flat"],
        "ingredients": ["Ceramides", "Niacinamide", "Hyaluronic Acid", "Glycerin"],
        "usage_instructions": "Wet skin with lukewarm water, massage foaming gel gently AM/PM, and rinse.",
        "notes": "Fragrance-free gel cleanser with 3 essential ceramides and niacinamide.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Bioderma Sensibio Gel Moussant",
        "brand": "Bioderma",
        "category": "Cleanser",
        "price_inr": 749.0,
        "price_tier": "Mid-range",
        "product_size": "100 ml",
        "rating": 4.4,
        "product_url": "https://www.bioderma-india.in/our-products/sensibio",
        "image_url": "products/bioderma_sensibio_gel.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Uncertain"],
        "target_concerns": ["fluid_filled", "sensitivity", "rough_or_flaky", "flat"],
        "ingredients": ["Glycerin"],
        "usage_instructions": "Apply to wet face AM and PM, work into a mild foam, rinse, and pat dry.",
        "notes": "Soothing micellar foaming gel formulated for sensitive and reactive skin.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    # --- MOISTURIZERS ---
    {
        "name": "Minimalist Marula Oil 5% Moisturizer",
        "brand": "Minimalist",
        "category": "Moisturizer",
        "price_inr": 299.0,
        "price_tier": "Budget",
        "product_size": "50 g",
        "rating": 4.3,
        "product_url": "https://beminimalist.co/products/marula-oil-05-moisturizer",
        "image_url": "products/minimalist_marula_moisturizer.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "dryness", "sensitivity"],
        "ingredients": ["Hyaluronic Acid", "Glycerin", "Panthenol"],
        "usage_instructions": "Apply evenly to face and neck AM and PM after cleansing or serum.",
        "notes": "Rich, fragrance-free nourishing cream designed for dry and flaky skin.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Minimalist Vitamin B5 10% Moisturizer",
        "brand": "Minimalist",
        "category": "Moisturizer",
        "price_inr": 349.0,
        "price_tier": "Budget",
        "product_size": "50 g",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/vitamin-b5-10-moisturizer",
        "image_url": "products/minimalist_b5_moisturizer.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal"],
        "target_concerns": ["raised_or_bumpy", "oiliness", "flat"],
        "ingredients": ["Panthenol", "Glycerin", "Hyaluronic Acid"],
        "usage_instructions": "Apply a thin layer AM and PM on cleansed skin; layer under SPF in the morning.",
        "notes": "Oil-free, fragrance-free lightweight soothing gel-cream with 10% Panthenol.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Re'equil Ceramide & Hyaluronic Acid Moisturiser",
        "brand": "Re'equil",
        "category": "Moisturizer",
        "price_inr": 395.0,
        "price_tier": "Budget",
        "product_size": "100 g",
        "rating": 4.4,
        "product_url": "https://www.reequil.com/products/ceramide-hyaluronic-acid-moisturiser",
        "image_url": "products/reequil_ceramide_moisturizer.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "dryness", "raised_or_bumpy"],
        "ingredients": ["Ceramides", "Hyaluronic Acid", "Squalane", "Panthenol", "Fragrance"],
        "usage_instructions": "Apply on slightly damp face and neck morning and evening.",
        "notes": "Barrier-restoring ceramide cream; note: contains mild fragrance near end of INCI.",
        "is_sample_catalog": False,
        "is_fragrance_free": False,
        "spf_rating": None,
    },
    {
        "name": "Simple Kind to Skin Hydrating Light Moisturiser",
        "brand": "Simple",
        "category": "Moisturizer",
        "price_inr": 499.0,
        "price_tier": "Budget",
        "product_size": "125 ml",
        "rating": 4.4,
        "product_url": "https://www.simpleskincare.in/products/simple-kind-to-skin-hydrating-light-moisturiser-125ml",
        "image_url": "products/simple_hydrating_moisturizer.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal", "Dry", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "flat"],
        "ingredients": ["Glycerin", "Niacinamide", "Panthenol"],
        "usage_instructions": "Smooth gently over face and neck morning and evening.",
        "notes": "Fragrance-free, lightweight daily lotion suitable for sensitive and acne-prone skin.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Dot & Key Ceramides & Hyaluronic Barrier Repair Moisturizer",
        "brand": "Dot & Key",
        "category": "Moisturizer",
        "price_inr": 595.0,
        "price_tier": "Mid-range",
        "product_size": "100 g",
        "rating": 4.5,
        "product_url": "https://www.dotandkey.com",
        "image_url": "products/dotkey_barrier_moisturizer.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "flat"],
        "ingredients": ["Ceramides", "Hyaluronic Acid", "Glycerin"],
        "usage_instructions": "Apply generously AM and PM after cleanser or serum.",
        "notes": "Fragrance-free 5-ceramide barrier moisturizer with Hyaluronic Acid.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Bioderma Atoderm Crème Ultra",
        "brand": "Bioderma",
        "category": "Moisturizer",
        "price_inr": 695.0,
        "price_tier": "Mid-range",
        "product_size": "200 ml",
        "rating": 4.5,
        "product_url": "https://www.bioderma-india.in/our-products/atoderm",
        "image_url": "products/bioderma_atoderm_creme.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "dryness"],
        "ingredients": ["Niacinamide", "Glycerin"],
        "usage_instructions": "Apply once or twice daily to cleansed, slightly damp skin.",
        "notes": "Dermatologist-grade fragrance-free lipid-replenishing moisturizer for dry skin.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Neutrogena Hydro Boost Water Gel",
        "brand": "Neutrogena",
        "category": "Moisturizer",
        "price_inr": 1190.0,
        "price_tier": "Premium",
        "product_size": "50 g",
        "rating": 4.4,
        "product_url": "https://www.neutrogena.in",
        "image_url": "products/neutrogena_hydro_boost.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal"],
        "target_concerns": ["flat", "raised_or_bumpy", "dryness"],
        "ingredients": ["Hyaluronic Acid", "Glycerin", "Fragrance"],
        "usage_instructions": "Apply evenly to face and neck AM and PM; contains light fragrance.",
        "notes": "Refreshing water-gel moisturizer with Hyaluronic Acid; excluded if fragrance allergy is set.",
        "is_sample_catalog": False,
        "is_fragrance_free": False,
        "spf_rating": None,
    },
    {
        "name": "CeraVe Moisturising Cream",
        "brand": "CeraVe",
        "category": "Moisturizer",
        "price_inr": 1199.0,
        "price_tier": "Premium",
        "product_size": "177 ml",
        "rating": 4.4,
        "product_url": "https://www.ceraveindia.com",
        "image_url": "products/cerave_moisturising_cream.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "dryness"],
        "ingredients": ["Ceramides", "Hyaluronic Acid", "Glycerin"],
        "usage_instructions": "Apply liberally AM and PM to dry or compromised skin areas.",
        "notes": "Fragrance-free MVE ceramide cream for deep, 24-hour barrier hydration.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    # --- SUNSCREENS ---
    {
        "name": "Minimalist Light Fluid SPF 50 PA++++ Sunscreen",
        "brand": "Minimalist",
        "category": "Sunscreen",
        "price_inr": 499.0,
        "price_tier": "Budget",
        "product_size": "50 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/light-fluid-spf-50-sunscreen",
        "image_url": "products/minimalist_fluid_sunscreen.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal", "Dry", "Uncertain"],
        "target_concerns": ["darkening", "raised_or_bumpy", "rough_or_flaky", "flat", "fluid_filled"],
        "ingredients": ["Glycerin"],
        "usage_instructions": "Apply two finger-lengths generously as final morning step; reapply every 2-3 hours outdoors.",
        "notes": "Fragrance-free, zero-white-cast water-resistant broad-spectrum SPF 50.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": 50,
    },
    {
        "name": "The Derma Co 1% Hyaluronic Sunscreen Aqua Gel SPF 50",
        "brand": "The Derma Co",
        "category": "Sunscreen",
        "price_inr": 499.0,
        "price_tier": "Budget",
        "product_size": "50 g",
        "rating": 4.4,
        "product_url": "https://thedermaco.com/products/1-hyaluronic-sunscreen-aqua-gel-50g",
        "image_url": "products/dermaco_hyaluronic_sunscreen.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal", "Dry", "Uncertain"],
        "target_concerns": ["darkening", "rough_or_flaky", "flat", "fluid_filled"],
        "ingredients": ["Hyaluronic Acid", "Glycerin"],
        "usage_instructions": "Apply generously 15 minutes before sun exposure every morning.",
        "notes": "Fragrance-free lightweight aqua-gel sunscreen with Hyaluronic Acid and Vitamin E.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": 50,
    },
    {
        "name": "Re'equil Ultra Matte Dry Touch Sunscreen Gel SPF 50",
        "brand": "Re'equil",
        "category": "Sunscreen",
        "price_inr": 645.0,
        "price_tier": "Mid-range",
        "product_size": "50 g",
        "rating": 4.5,
        "product_url": "https://www.reequil.com/products/ultra-matte-dry-touch-sunscreen-gel-spf-50-pa",
        "image_url": "products/reequil_matte_sunscreen.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal"],
        "target_concerns": ["darkening", "raised_or_bumpy", "flat"],
        "ingredients": ["Zinc Oxide", "Fragrance"],
        "usage_instructions": "Apply evenly over face and neck as the final AM step; water-resistant.",
        "notes": "Velvety matte finish hybrid sunscreen with Zinc Oxide; some batches list trace fragrance.",
        "is_sample_catalog": False,
        "is_fragrance_free": False,
        "spf_rating": 50,
    },
    {
        "name": "Neutrogena Ultra Sheer Dry-Touch Sunblock SPF 50+",
        "brand": "Neutrogena",
        "category": "Sunscreen",
        "price_inr": 780.0,
        "price_tier": "Mid-range",
        "product_size": "88 ml",
        "rating": 4.4,
        "product_url": "https://www.neutrogena.in/products/sun/neutrogena-ultra-sheer-dry-touch-sunscreen-spf-50",
        "image_url": "products/neutrogena_ultra_sheer.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal"],
        "target_concerns": ["darkening", "flat"],
        "ingredients": ["Fragrance"],
        "usage_instructions": "Apply 15 minutes prior to sun exposure and reapply every 2 hours outdoors.",
        "notes": "Broad-spectrum SPF 50+ sunblock; contains fragrance.",
        "is_sample_catalog": False,
        "is_fragrance_free": False,
        "spf_rating": 50,
    },
    # --- SERUMS ---
    {
        "name": "The Derma Co 5% Niacinamide Daily Face Serum",
        "brand": "The Derma Co",
        "category": "Serum",
        "price_inr": 499.0,
        "price_tier": "Budget",
        "product_size": "30 ml",
        "rating": 4.3,
        "product_url": "https://thedermaco.com",
        "image_url": "products/dermaco_niacinamide_5.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Oily", "Uncertain"],
        "target_concerns": ["darkening", "raised_or_bumpy", "flat"],
        "ingredients": ["Niacinamide", "Glycerin"],
        "usage_instructions": "Apply 3-4 drops on clean skin AM and PM before moisturizer.",
        "notes": "Gentle 5% niacinamide everyday serum suitable for tone evening and barrier support.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Plum 15% Vitamin C & Mandarin Glow Boost Serum",
        "brand": "Plum",
        "category": "Serum",
        "price_inr": 550.0,
        "price_tier": "Mid-range",
        "product_size": "20 ml",
        "rating": 4.4,
        "product_url": "https://plumgoodness.com/products/15-percent-vitamin-c-mandarin-glow-boost-serum-30-ml",
        "image_url": "products/plum_vitamin_c_15.jpg",
        "suitable_skin_types": ["Normal", "Combination", "Oily"],
        "target_concerns": ["darkening", "flat", "uneven_tone"],
        "ingredients": ["Vitamin C", "Glycerin"],
        "usage_instructions": "Apply 2-3 drops in the morning before moisturizer and SPF 50 sunscreen.",
        "notes": "Fragrance-free antioxidant Vitamin C serum for dullness and uneven tone.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Minimalist 5% Niacinamide Face Serum",
        "brand": "Minimalist",
        "category": "Serum",
        "price_inr": 599.0,
        "price_tier": "Mid-range",
        "product_size": "30 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/niacinamide-5",
        "image_url": "products/minimalist_niacinamide_5.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Oily", "Uncertain"],
        "target_concerns": ["raised_or_bumpy", "darkening", "oiliness", "flat"],
        "ingredients": ["Niacinamide", "Hyaluronic Acid", "Glycerin"],
        "usage_instructions": "Apply 2-3 drops AM or PM after cleansing, followed by moisturizer.",
        "notes": "Fragrance-free 5% niacinamide + 1% hyaluronic acid daily barrier serum.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "The Derma Co 10% Niacinamide Face Serum",
        "brand": "The Derma Co",
        "category": "Serum",
        "price_inr": 599.0,
        "price_tier": "Mid-range",
        "product_size": "30 ml",
        "rating": 4.4,
        "product_url": "https://thedermaco.com/products/10-niacinamide-face-serum-with-zinc-pca-for-acne-marks-30ml",
        "image_url": "products/dermaco_niacinamide_10.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal"],
        "target_concerns": ["raised_or_bumpy", "darkening", "oiliness"],
        "ingredients": ["Niacinamide", "Glycerin"],
        "usage_instructions": "Apply 2-3 drops once or twice daily before moisturizer; patch test if reactive.",
        "notes": "Fragrance-free 10% niacinamide with Zinc PCA for shine and blemish marks.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Minimalist 2% Hyaluronic Acid + PGA Face Serum",
        "brand": "Minimalist",
        "category": "Serum",
        "price_inr": 599.0,
        "price_tier": "Mid-range",
        "product_size": "30 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/2-hyaluronic-acid",
        "image_url": "products/minimalist_hyaluronic_2.jpg",
        "suitable_skin_types": ["Dry", "Normal", "Combination", "Oily", "Uncertain"],
        "target_concerns": ["rough_or_flaky", "fluid_filled", "sensitivity", "flat"],
        "ingredients": ["Hyaluronic Acid", "Panthenol", "Glycerin"],
        "usage_instructions": "Apply 2-3 drops to slightly damp skin AM and PM before moisturizer.",
        "notes": "Fragrance-free multi-molecular Hyaluronic Acid + Vitamin B5 hydration serum.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "The Derma Co 2% Kojic Acid Face Serum",
        "brand": "The Derma Co",
        "category": "Serum",
        "price_inr": 599.0,
        "price_tier": "Mid-range",
        "product_size": "30 ml",
        "rating": 4.3,
        "product_url": "https://thedermaco.com/products/2-kojic-acid-face-serum-30ml",
        "image_url": "products/dermaco_kojic_2.jpg",
        "suitable_skin_types": ["Oily", "Normal", "Combination", "Dry", "Uncertain"],
        "target_concerns": ["darkening", "uneven_tone"],
        "ingredients": ["Niacinamide", "Glycerin"],
        "usage_instructions": "Apply 2-3 drops in the evening or morning before moisturizer and SPF 50.",
        "notes": "Fragrance-free serum combining 2% Kojic Acid, Alpha Arbutin, and Niacinamide for dark spots.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    # --- NIGHT TREATMENTS ---
    {
        "name": "Dot & Key Cica Calming Skin Renewing Night Gel",
        "brand": "Dot & Key",
        "category": "Night Treatment",
        "price_inr": 495.0,
        "price_tier": "Budget",
        "product_size": "60 ml",
        "rating": 4.3,
        "product_url": "https://www.dotandkey.com/products/cica-calming-skin-renewing-night-gel",
        "image_url": "products/dotkey_cica_night_gel.jpg",
        "suitable_skin_types": ["Oily", "Combination", "Normal", "Uncertain"],
        "target_concerns": ["raised_or_bumpy", "fluid_filled", "sensitivity"],
        "ingredients": ["Niacinamide", "Ceramides", "Hyaluronic Acid", "Glycerin"],
        "usage_instructions": "Apply an even layer as your evening gel treatment after cleansing.",
        "notes": "Cooling Cica, Niacinamide, and Ceramide night gel without synthetic fragrance.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Plum Green Tea Renewed Clarity Night Gel",
        "brand": "Plum",
        "category": "Night Treatment",
        "price_inr": 575.0,
        "price_tier": "Mid-range",
        "product_size": "50 ml",
        "rating": 4.3,
        "product_url": "https://plumgoodness.com/products/green-tea-renewed-clarity-night-gel",
        "image_url": "products/plum_greentea_night_gel.jpg",
        "suitable_skin_types": ["Oily", "Combination"],
        "target_concerns": ["raised_or_bumpy", "oiliness", "darkening"],
        "ingredients": ["Glycolic Acid", "Fragrance"],
        "usage_instructions": "Apply a thin layer at night; follow with broad-spectrum SPF the next morning.",
        "notes": "Lightweight green tea & glycolic acid gel for oily skin; contains added fragrance.",
        "is_sample_catalog": False,
        "is_fragrance_free": False,
        "spf_rating": None,
    },
    {
        "name": "Minimalist 0.3% Retinol + Q10 Face Serum",
        "brand": "Minimalist",
        "category": "Night Treatment",
        "price_inr": 599.0,
        "price_tier": "Mid-range",
        "product_size": "30 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co/products/retinol-0-3",
        "image_url": "products/minimalist_retinol_03.jpg",
        "suitable_skin_types": ["Oily", "Normal", "Combination"],
        "target_concerns": ["darkening", "raised_or_bumpy"],
        "ingredients": ["Retinol", "Squalane"],
        "usage_instructions": "Apply 2-3 drops 2-3 nights per week on dry skin before moisturizer; wear SPF 50 in AM.",
        "notes": "Fragrance-free waterless Retinol in Squalane; avoid mixing with exfoliating acids.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
    {
        "name": "Minimalist 10% AHA BHA Face Exfoliator",
        "brand": "Minimalist",
        "category": "Night Treatment",
        "price_inr": 599.0,
        "price_tier": "Mid-range",
        "product_size": "30 ml",
        "rating": 4.4,
        "product_url": "https://beminimalist.co",
        "image_url": "products/minimalist_aha_bha_10.jpg",
        "suitable_skin_types": ["Oily", "Normal", "Combination"],
        "target_concerns": ["rough_or_flaky", "darkening", "raised_or_bumpy"],
        "ingredients": ["Glycolic Acid", "Lactic Acid", "Salicylic Acid", "Hyaluronic Acid"],
        "usage_instructions": "Use 1-2 evenings per week only; follow with moisturizer and daily morning SPF.",
        "notes": "Fragrance-free overnight AHA + BHA exfoliating serum for uneven texture and tone.",
        "is_sample_catalog": False,
        "is_fragrance_free": True,
        "spf_rating": None,
    },
]

# Backward-compatible alias if any external code references the legacy constant name.
CURATED_SAMPLE_PRODUCTS = CURATED_PRODUCTS

LEGACY_SAMPLE_PRODUCT_MAP: dict[str, str] = {
    "Sample Gentle Hydrating Cleanser (Glycerin + Ceramides)": "Cetaphil Gentle Skin Cleanser",
    "Sample Balancing Gel Cleanser (Niacinamide + Glycerin)": "Simple Kind to Skin Refreshing Facial Wash",
    "Sample Clarifying BHA Wash (Salicylic Acid 2% + Glycerin)": "Minimalist 2% Salicylic Acid + LHA Face Cleanser",
    "Sample Amino Soothing Cream Wash (Ceramides + Squalane)": "CeraVe Foaming Cleanser",
    "Sample Lightweight Oil-Free Gel Moisturizer (Hyaluronic Acid + Niacinamide)": "Minimalist Vitamin B5 10% Moisturizer",
    "Sample Daily Ceramide Barrier Lotion (Ceramides + Glycerin + Panthenol)": "Simple Kind to Skin Hydrating Light Moisturiser",
    "Sample Rich Barrier Recovery Cream (Ceramides + Squalane + Hyaluronic Acid)": "Dot & Key Ceramides & Hyaluronic Barrier Repair Moisturizer",
    "Sample Triple-Lipid Comfort Cream (Ceramides + Niacinamide + Fragrance)": "Neutrogena Hydro Boost Water Gel",
    "Sample Mineral Broad-Spectrum SPF 50 Fluid (Zinc Oxide + Niacinamide)": "Minimalist Light Fluid SPF 50 PA++++ Sunscreen",
    "Sample Hydrating Mineral SPF 30 Cream (Zinc Oxide + Ceramides + Hyaluronic Acid)": "The Derma Co 1% Hyaluronic Sunscreen Aqua Gel SPF 50",
    "Sample Invisible Matte SPF 50 Shield (Zinc Oxide + Panthenol)": "Re'equil Ultra Matte Dry Touch Sunscreen Gel SPF 50",
    "Sample Niacinamide 5% + Zinc Calm Serum (Niacinamide + Glycerin + Panthenol)": "The Derma Co 5% Niacinamide Daily Face Serum",
    "Sample Multi-Weight Hyaluronic Serum (Hyaluronic Acid + Panthenol + Glycerin)": "Minimalist 2% Hyaluronic Acid + PGA Face Serum",
    "Sample Azelaic Acid 10% Soothing Emulsion (Azelaic Acid + Niacinamide + Glycerin)": "The Derma Co 2% Kojic Acid Face Serum",
    "Sample Vitamin C + E Brightening Drops (Vitamin C + Glycerin)": "Plum 15% Vitamin C & Mandarin Glow Boost Serum",
    "Sample Lactic Acid 5% Gentle Resurfacing Serum (Lactic Acid + Hyaluronic Acid)": "Minimalist 10% AHA BHA Face Exfoliator",
    "Sample Ceramide Overnight Recovery Balm (Ceramides + Panthenol + Squalane)": "Dot & Key Cica Calming Skin Renewing Night Gel",
    "Sample Encapsulated Retinol 0.3% Night Cream (Retinol + Ceramides + Hyaluronic Acid)": "Minimalist 0.3% Retinol + Q10 Face Serum",
    "Sample Glycolic 8% Overnight Smoothing Gel (Glycolic Acid + Glycerin)": "Plum Green Tea Renewed Clarity Night Gel",
}


def _resolve_mapped_product(
    legacy_name: str | None,
    category: str | None,
    products_by_name: dict[str, Product],
    products_by_id: dict[int, Product],
    product_id: int | None = None,
) -> Product | None:
    """Resolve a saved recommendation/routine reference to its genuine branded Product."""
    name = str(legacy_name or "").strip()
    mapped_name = LEGACY_SAMPLE_PRODUCT_MAP.get(name, name)
    if mapped_name in products_by_name:
        return products_by_name[mapped_name]
    if product_id and product_id in products_by_id:
        return products_by_id[product_id]
    cat_lower = str(category or "").strip().lower()
    if cat_lower:
        for prod in products_by_name.values():
            if prod.category.lower() == cat_lower:
                return prod
    return next(iter(products_by_name.values()), None)


def migrate_legacy_user_product_references(
    db: Session,
    products_by_name: dict[str, Product] | None = None,
) -> dict[str, int]:
    """Upgrade saved recommendation and routine rows from legacy sample/USD data to real INR products."""
    if products_by_name is None:
        products_by_name = {prod.name: prod for prod in db.scalars(select(Product)).all()}
    if not products_by_name:
        return {"updated_recommendations": 0, "updated_routine_items": 0}
    products_by_id = {prod.id: prod for prod in products_by_name.values()}

    updated_recs = 0
    recs = db.scalars(select(Recommendation)).all()
    for rec in recs:
        title = str(rec.title or "").strip()
        is_legacy = (
            title.startswith("Sample ")
            or title in LEGACY_SAMPLE_PRODUCT_MAP
            or str(rec.original_currency or "").upper() != "INR"
            or not str(rec.brand or "").strip()
            or not str(rec.image_url or "").strip()
            or rec.product_id not in products_by_id
            or float(rec.score or 0.0) > 1.0
        )
        if not is_legacy:
            continue
        prod = _resolve_mapped_product(
            title,
            rec.category,
            products_by_name,
            products_by_id,
            product_id=rec.product_id,
        )
        if prod is None:
            continue
        price_inr = float(prod.price_inr)
        rec.product_id = prod.id
        rec.title = prod.name
        rec.brand = prod.brand
        rec.ingredients_json = list(prod.ingredients_json or [])
        rec.price_inr = price_inr
        rec.original_currency = "INR"
        rec.estimated_price_range = f"{format_inr(price_inr)} ({prod.price_tier})"
        rec.product_size = prod.product_size
        rec.rating = prod.rating
        rec.product_url = prod.product_url
        rec.image_url = prod.image_url
        rec.score = normalize_match_score(rec.score or 0.0)
        updated_recs += 1

    updated_routines = 0
    routine_items = db.scalars(select(RoutineItem)).all()
    for item in routine_items:
        pname = str(item.product_name or "").strip()
        brand_str = str(item.brand or "").strip()
        is_legacy = (
            pname.startswith("Sample ")
            or pname in LEGACY_SAMPLE_PRODUCT_MAP
            or "Sample" in brand_str
            or str(item.original_currency or "").upper() != "INR"
            or not str(item.image_url or "").strip()
            or item.product_id not in products_by_id
            or float(item.price_inr or 0.0) <= 0.0
        )
        if not is_legacy:
            continue
        prod = _resolve_mapped_product(
            pname,
            item.category,
            products_by_name,
            products_by_id,
            product_id=item.product_id,
        )
        if prod is None:
            continue
        price_inr = float(prod.price_inr)
        item.product_id = prod.id
        item.product_name = prod.name
        item.brand = prod.brand
        item.ingredients_json = list(prod.ingredients_json or [])
        item.price_inr = price_inr
        item.price_usd = convert_inr_to_usd(price_inr)
        item.original_currency = "INR"
        item.product_size = prod.product_size
        item.product_url = prod.product_url
        item.image_url = prod.image_url
        updated_routines += 1

    if updated_recs or updated_routines:
        db.commit()
    return {
        "updated_recommendations": updated_recs,
        "updated_routine_items": updated_routines,
    }


def seed_catalog(db: Session, force: bool = False) -> dict[str, int]:
    """Idempotently populate `ingredients`, `products`, and `product_ingredients`.

    Automatically replaces any legacy `is_sample_catalog=True` placeholder rows
    and upgrades saved user recommendations/routines with the verified branded
    Indian skincare catalog while preserving user data.
    """
    sample_count = int(
        db.scalar(select(func.count(Product.id)).where(Product.is_sample_catalog.is_(True))) or 0
    )
    if sample_count > 0:
        db.execute(delete(Product).where(Product.is_sample_catalog.is_(True)))
        db.commit()
        force = True

    if not force:
        ing_count = int(db.scalar(select(func.count(Ingredient.id))) or 0)
        prod_count = int(db.scalar(select(func.count(Product.id))) or 0)
        if ing_count >= len(CURATED_INGREDIENTS) and prod_count >= len(CURATED_PRODUCTS):
            migrated = migrate_legacy_user_product_references(db)
            return {
                "created_ingredients": 0,
                "created_products": 0,
                "created_links": 0,
                "total_ingredients": ing_count,
                "total_products": prod_count,
                **migrated,
            }

    existing_ingredients = {
        ing.name: ing for ing in db.scalars(select(Ingredient)).all()
    }
    created_ingredients = 0
    for item in CURATED_INGREDIENTS:
        if item["name"] not in existing_ingredients:
            ing = Ingredient(
                name=item["name"],
                purpose=item["purpose"],
                description=item["description"],
                benefits=item["benefits"],
                cautions=item["cautions"],
                usage_info=item["usage_info"],
                compatible_concerns_json=item["compatible_concerns"],
                skin_compatibility_json=item["skin_compatibility"],
                avoid_combinations_json=item["avoid_combinations"],
            )
            db.add(ing)
            db.flush()
            existing_ingredients[ing.name] = ing
            created_ingredients += 1

    existing_products = {
        prod.name: prod for prod in db.scalars(select(Product)).all()
    }
    created_products = 0
    created_links = 0

    for item in CURATED_PRODUCTS:
        price_inr = float(item["price_inr"])
        price_usd = convert_inr_to_usd(price_inr)
        prod = existing_products.get(item["name"])
        if prod is None:
            prod = Product(
                name=item["name"],
                brand=item["brand"],
                category=item["category"],
                price_usd=price_usd,
                price_inr=price_inr,
                original_currency="INR",
                price_tier=item["price_tier"],
                product_size=item["product_size"],
                rating=item["rating"],
                product_url=item["product_url"],
                image_url=item["image_url"],
                suitable_skin_types_json=item["suitable_skin_types"],
                target_concerns_json=item["target_concerns"],
                ingredients_json=item["ingredients"],
                usage_instructions=item["usage_instructions"],
                notes=item["notes"],
                is_sample_catalog=item["is_sample_catalog"],
                is_fragrance_free=item["is_fragrance_free"],
                spf_rating=item["spf_rating"],
            )
            db.add(prod)
            db.flush()
            existing_products[prod.name] = prod
            created_products += 1
        else:
            # Keep existing product metadata fresh when force=True
            prod.brand = item["brand"]
            prod.category = item["category"]
            prod.price_usd = price_usd
            prod.price_inr = price_inr
            prod.original_currency = "INR"
            prod.price_tier = item["price_tier"]
            prod.product_size = item["product_size"]
            prod.rating = item["rating"]
            prod.product_url = item["product_url"]
            prod.image_url = item["image_url"]
            prod.suitable_skin_types_json = item["suitable_skin_types"]
            prod.target_concerns_json = item["target_concerns"]
            prod.ingredients_json = item["ingredients"]
            prod.usage_instructions = item["usage_instructions"]
            prod.notes = item["notes"]
            prod.is_sample_catalog = item["is_sample_catalog"]
            prod.is_fragrance_free = item["is_fragrance_free"]
            prod.spf_rating = item["spf_rating"]

        existing_link_ids = {
            link.ingredient_id
            for link in db.scalars(
                select(ProductIngredient).where(ProductIngredient.product_id == prod.id)
            ).all()
        }
        for ing_name in item["ingredients"]:
            ing = existing_ingredients.get(ing_name)
            if ing and ing.id not in existing_link_ids:
                db.add(
                    ProductIngredient(
                        product_id=prod.id,
                        ingredient_id=ing.id,
                        role_note="key_ingredient",
                    )
                )
                existing_link_ids.add(ing.id)
                created_links += 1

    db.commit()
    migrated = migrate_legacy_user_product_references(
        db, products_by_name=existing_products
    )
    return {
        "created_ingredients": created_ingredients,
        "created_products": created_products,
        "created_links": created_links,
        "total_ingredients": len(existing_ingredients),
        "total_products": len(existing_products),
        **migrated,
    }
