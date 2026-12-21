"""Page 4: Skin Profile Questionnaire, Allergies & Preferences."""

import html

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_skeleton_profile,
)
from frontend.falling_text import render_falling_welcome_banner
from utils.currency import format_budget_label


COMMON_ALLERGENS = [
    "Fragrance",
    "Salicylic Acid",
    "Glycolic Acid",
    "Lactic Acid",
    "Retinol",
    "Vitamin C",
    "Niacinamide",
    "Azelaic Acid",
]

PRODUCT_CATEGORIES = [
    "Cleanser",
    "Moisturizer",
    "Sunscreen",
    "Serum",
    "Night Treatment",
]


def render_skin_profile_page() -> None:
    """Collect skin questionnaire answers, allergies, sensitivities, and budget preferences."""
    render_falling_welcome_banner(
        eyebrow="Rituals & Care",
        title="Skin Profile & Preferences",
        subtitle="Tailor your skin questionnaire, declared allergens, and daily budget preferences.",
        image_uri=get_image_data_uri("banners/banner_skin_profile.jpg"),
        key="derma_banner_skin_profile",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Skin Profile"):
        return

    client = get_api_client()
    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_skeleton_profile()
    try:
        prefs = client.get_preferences()
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return
    skeleton_slot.empty()

    skin_est = html.escape(str(prefs.get("skin_type_estimate", "Uncertain")))
    rationale = html.escape(str(prefs.get("skin_profile_rationale", "")))
    st.html(
        f'<div class="derma-notice-card">'
        f'<span class="derma-pill-accent">Current Estimate: {skin_est}</span>'
        f'<div style="margin-top:0.35rem;">{rationale}</div>'
        f'</div>'
    )

    q_saved = dict(prefs.get("questionnaire") or {})
    questions = prefs.get("questionnaire_questions") or [
        {"key": "oily_day", "question": "Does your face become oily during the day?"},
        {"key": "tight_after_wash", "question": "Does your skin feel tight after washing?"},
        {"key": "dry_cheeks", "question": "Do you experience dryness around your cheeks?"},
        {"key": "oily_tzone", "question": "Does your forehead and nose become oily?"},
        {"key": "frequent_irritation", "question": "Does your skin frequently feel irritated?"},
    ]

    with st.form("skin_profile_form"):
        col_q, col_a = st.columns([1, 1.15])
        with col_q:
            st.markdown("### 1. Skin Questionnaire")
            q_answers: dict[str, bool] = {}
            for item in questions:
                key = item["key"]
                q_answers[key] = st.checkbox(item["question"], value=bool(q_saved.get(key, False)))

        with col_a:
            st.markdown("### 2. Allergies & Sensitivities")
            saved_allergies = list(prefs.get("allergies") or [])
            preset_selected = [a for a in COMMON_ALLERGENS if a.lower() in {x.lower() for x in saved_allergies}]
            extra_allergies = [a for a in saved_allergies if a.lower() not in {x.lower() for x in COMMON_ALLERGENS}]

            selected_allergies = st.multiselect(
                "Declared ingredient allergies (excluded from recommendations)",
                options=COMMON_ALLERGENS,
                default=preset_selected,
            )
            custom_allergies_str = st.text_input(
                "Other allergies (comma-separated)",
                value=", ".join(extra_allergies),
                placeholder="e.g., essential oils, lanolin",
            )
            saved_sens = list(prefs.get("sensitivities") or [])
            sens_str = st.text_input(
                "Ingredient sensitivities (comma-separated)",
                value=", ".join(saved_sens),
                placeholder="e.g., retinol, glycolic acid",
            )

        st.divider()
        st.markdown("### 3. Budget & Routine Preferences")
        col_b1, col_b2, col_b3 = st.columns(3)
        budget_options = ["Budget", "Mid-range", "Premium", "Custom"]
        cur_budget = prefs.get("budget_range", "Mid-range")
        if cur_budget.lower() == "low":
            cur_budget = "Budget"
        elif cur_budget.lower() == "medium":
            cur_budget = "Mid-range"
        elif cur_budget.lower() == "high":
            cur_budget = "Premium"
        budget_idx = budget_options.index(cur_budget) if cur_budget in budget_options else 1

        with col_b1:
            budget_choice = st.selectbox(
                "Budget Tier (INR)",
                budget_options,
                index=budget_idx,
                format_func=lambda b: format_budget_label(b),
            )
        with col_b2:
            raw_custom = prefs.get("custom_budget_max")
            default_custom_inr = float(raw_custom) if raw_custom and float(raw_custom) >= 100 else 800.0
            custom_max = st.number_input(
                "Custom Max Price (INR)",
                min_value=100.0,
                max_value=10000.0,
                value=default_custom_inr,
                step=50.0,
                help="Applied only when Budget Tier is set to Custom.",
            )
        with col_b3:
            comp_options = ["simple", "standard"]
            cur_comp = prefs.get("preferred_routine_complexity", "simple")
            comp_idx = comp_options.index(cur_comp) if cur_comp in comp_options else 0
            complexity = st.selectbox("Routine Complexity", comp_options, index=comp_idx)

        preferred_cats = st.multiselect(
            "Preferred product categories (optional)",
            options=PRODUCT_CATEGORIES,
            default=[c for c in (prefs.get("preferred_categories") or []) if c in PRODUCT_CATEGORIES],
        )

        submitted = st.form_submit_button("Save Profile & Estimate Skin Type", type="primary", use_container_width=True)

    if submitted:
        combined_allergies = list(selected_allergies)
        for token in custom_allergies_str.split(","):
            cleaned = token.strip()
            if cleaned and cleaned.lower() not in {a.lower() for a in combined_allergies}:
                combined_allergies.append(cleaned)

        combined_sens = [t.strip() for t in sens_str.split(",") if t.strip()]
        payload = {
            "questionnaire": q_answers,
            "allergies": combined_allergies,
            "sensitivities": combined_sens,
            "budget_range": budget_choice,
            "custom_budget_max": custom_max if budget_choice == "Custom" else None,
            "preferred_routine_complexity": complexity,
            "preferred_categories": preferred_cats,
        }
        skeleton_save = st.empty()
        with skeleton_save.container():
            render_skeleton_profile()
        try:
            updated = client.save_preferences(payload)
            skeleton_save.empty()
            st.success(
                f"Saved! Estimated Skin Profile: **{updated['skin_type_estimate']}** — "
                f"{updated['skin_profile_rationale']}"
            )
        except APIError as exc:
            skeleton_save.empty()
            handle_api_error(exc)
