"""Page 5: Personalized Allergy-Safe Skincare Recommendations."""

import html

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    clean_user_facing_text,
    format_product_price,
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_product_showcase_card,
    render_skeleton_product_cards,
)
from frontend.falling_text import render_falling_welcome_banner
from utils.currency import format_budget_label, format_inr


def render_recommendations_page() -> None:
    """Generate and inspect personalized recommendations matched to skin attributes, allergies, and INR budget."""
    render_falling_welcome_banner(
        eyebrow="Rituals & Care",
        title="Recommended Products",
        subtitle="Authentic Indian & dermatologist-trusted skincare matched to your skin profile, allergies, and INR budget.",
        image_uri=get_image_data_uri("banners/banner_recommendations.jpg"),
        key="derma_banner_recommendations",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Recommendations"):
        return

    client = get_api_client()
    try:
        prefs = client.get_preferences()
    except APIError as exc:
        handle_api_error(exc)
        return

    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            budget_opts = ["Use Saved", "Budget", "Mid-range", "Premium", "Custom"]
            budget_sel = st.selectbox(
                "Budget Tier Override",
                budget_opts,
                format_func=lambda b: "Use Saved" if b == "Use Saved" else format_budget_label(b),
            )
        with c2:
            saved_custom = float(prefs.get("custom_budget_max") or 800.0)
            custom_price = st.number_input(
                "Custom Max Price (INR)",
                min_value=100.0,
                max_value=10000.0,
                value=max(100.0, saved_custom),
                step=50.0,
            )
        with c3:
            extra_allergy = st.text_input(
                "Temporary allergen exclusion",
                placeholder="e.g., niacinamide",
            )

        skin_lbl = html.escape(str(prefs.get("skin_type_estimate", "Uncertain")))
        budget_lbl = html.escape(
            format_budget_label(prefs.get("budget_range", "Mid-range"), prefs.get("custom_budget_max"))
        )
        allergies_lbl = html.escape(", ".join(prefs.get("allergies") or []) or "None")
        st.html(
            f'<div><span class="derma-pill-tag">Profile: {skin_lbl}</span>'
            f'<span class="derma-pill-tag">Budget: {budget_lbl}</span>'
            f'<span class="derma-pill-accent">Excluded: {allergies_lbl}</span></div>'
        )

        if st.button("Generate Personalized Recommendations", type="primary", use_container_width=True):
            payload: dict = {}
            if st.session_state.get("selected_analysis_id"):
                payload["analysis_id"] = st.session_state["selected_analysis_id"]
            if budget_sel != "Use Saved":
                payload["budget_range"] = budget_sel
                if budget_sel == "Custom":
                    payload["custom_budget_max"] = custom_price
            if extra_allergy.strip():
                payload["allergies"] = list(prefs.get("allergies") or []) + [
                    x.strip() for x in extra_allergy.split(",") if x.strip()
                ]
            skeleton_gen = st.empty()
            with skeleton_gen.container():
                render_skeleton_product_cards(4)
            try:
                gen_res = client.generate_recommendations(payload)
                st.session_state["last_generated_recs"] = gen_res
                skeleton_gen.empty()
                st.success("Personalized recommendations updated.")
            except APIError as exc:
                skeleton_gen.empty()
                handle_api_error(exc)

    try:
        saved = client.get_recommendation_history()
        catalog = client.get_products()
    except APIError as exc:
        handle_api_error(exc)
        return

    catalog_by_id = {p["id"]: p for p in catalog.get("items", [])}
    catalog_by_name = {p["name"]: p for p in catalog.get("items", [])}

    gen_res = st.session_state.get("last_generated_recs")
    if gen_res and gen_res.get("safety_notices"):
        with st.container(border=True):
            st.markdown("**Safety Filters Applied**")
            for note in gen_res["safety_notices"]:
                st.markdown(f"- {clean_user_facing_text(str(note))}")

    items = (gen_res or {}).get("recommendations") or saved.get("items", [])
    if not items:
        st.info("Click **Generate Personalized Recommendations** above to compute your tailored matches.")
        return

    st.markdown(f"### Top {len(items)} Curated Matches")
    cols = st.columns(2)
    for idx, rec in enumerate(items):
        with cols[idx % 2]:
            title = rec.get("title") or rec.get("product_name") or "Recommended Product"
            cat_meta = catalog_by_id.get(rec.get("product_id")) or catalog_by_name.get(title) or {}
            # Preserve non-empty catalog metadata when saved history rows contain 0.0 / "" defaults.
            merged = {
                **cat_meta,
                **{k: v for k, v in rec.items() if v not in (None, "", 0, 0.0)},
            }
            price_txt = format_product_price(merged)
            render_product_showcase_card(
                title=title,
                brand=merged.get("brand") or cat_meta.get("brand") or "Curated Skincare",
                category=merged.get("category", "Serum"),
                price_txt=price_txt,
                rationale=merged.get("rationale") or merged.get("explanation") or "",
                ingredients=merged.get("ingredients") or [],
                usage=merged.get("usage_instructions") or cat_meta.get("usage_instructions") or "",
                score=float(merged["score"]) if merged.get("score") is not None else None,
                image_url=merged.get("image_url") or cat_meta.get("image_url") or "",
                product_size=merged.get("product_size") or cat_meta.get("product_size") or "",
                rating=merged.get("rating") if merged.get("rating") is not None else cat_meta.get("rating"),
                product_url=merged.get("product_url") or cat_meta.get("product_url") or "",
            )

    with st.expander(f"Browse Full Curated Product Catalog ({catalog.get('total', 0)} items)"):
        for p in catalog.get("items", []):
            p_price = format_inr(p["price_inr"]) if p.get("price_inr") else format_product_price(p)
            size_part = f" · {p['product_size']}" if p.get("product_size") else ""
            rating_part = f" · ★ {p['rating']:.1f}" if p.get("rating") else ""
            link_part = f" · [View Product]({p['product_url']})" if p.get("product_url") else ""
            st.markdown(
                f"- **{p['name']}** ({p['brand']}{size_part}) — *{p['category']}*, **{p_price}**{rating_part} · "
                f"Key ingredients: {', '.join(p.get('ingredients') or [])}{link_part}"
            )
