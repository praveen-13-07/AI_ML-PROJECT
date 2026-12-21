"""Page 7: Curated Cosmetic Ingredient Explorer."""

import html

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    format_attribute_name,
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_skeleton_product_cards,
)
from frontend.falling_text import render_falling_welcome_banner


CONCERN_OPTIONS = {
    "All": "All Concerns",
    "raised_or_bumpy": "Raised / Bumpy Texture",
    "rough_or_flaky": "Rough / Flaky Texture",
    "darkening": "Localized Darkening",
    "fluid_filled": "Fluid-Filled Appearance",
    "sensitivity": "Sensitivity & Redness",
}


def render_ingredient_explorer_page() -> None:
    """Search and explore curated skincare ingredients, benefits, and combination cautions."""
    render_falling_welcome_banner(
        eyebrow="Rituals & Care",
        title="Ingredient Explorer",
        subtitle="Explore active and barrier-supporting ingredients, usage notes, and pairing guidance.",
        image_uri=get_image_data_uri("banners/banner_ingredient_explorer.jpg"),
        key="derma_banner_ingredient_explorer",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Ingredient Explorer"):
        return

    client = get_api_client()

    c1, c2 = st.columns([2, 1])
    with c1:
        search_q = st.text_input(
            "Search by ingredient name or benefit",
            placeholder="e.g., Niacinamide, Retinol, Ceramides",
        )
    with c2:
        concern_filter = st.selectbox(
            "Filter by skin focus",
            list(CONCERN_OPTIONS.keys()),
            format_func=lambda k: CONCERN_OPTIONS[k],
        )

    concern_arg = None if concern_filter == "All" else concern_filter
    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_skeleton_product_cards(4)
    try:
        res = client.get_ingredients(search=search_q.strip() or None, concern=concern_arg)
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return
    skeleton_slot.empty()

    items = res.get("items", [])
    st.caption(f"Showing {res.get('total', 0)} curated ingredients")

    if not items:
        st.info("No ingredients matched your search criteria.")
        return

    cols = st.columns(2)
    for idx, ing in enumerate(items):
        with cols[idx % 2]:
            with st.container(border=True):
                st.markdown(f"### {ing['name']}")
                st.caption(ing["purpose"])
                if ing.get("description"):
                    st.write(ing["description"])

                skin_compat = ", ".join(ing.get("skin_compatibility") or []) or "All types"
                avoid = ing.get("avoid_combinations") or []
                avoid_txt = ", ".join(avoid) if avoid else "No major active conflicts"
                concerns_txt = ", ".join(
                    format_attribute_name(c) for c in (ing.get("compatible_concerns") or [])
                ) or "General care"

                st.markdown(f"**Benefits:** {ing['benefits']}")
                st.markdown(f"**Usage:** {ing.get('usage_info') or 'Follow product label instructions.'}")
                st.markdown(f"**Cautions:** {ing.get('cautions') or 'Low irritation risk.'}")
                st.html(
                    f'<div><span class="derma-pill-tag">{html.escape(skin_compat)}</span>'
                    f'<span class="derma-pill-gold">{html.escape(concerns_txt)}</span>'
                    f'<span class="derma-pill-accent">Avoid pairing: {html.escape(avoid_txt)}</span></div>'
                )
