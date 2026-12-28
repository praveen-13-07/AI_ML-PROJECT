"""Page 6: AM & PM Skincare Routine Dashboard and Step Customization."""

import html

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    clean_user_facing_text,
    format_product_price,
    get_api_client,
    get_image_data_uri,
    get_product_image_filename,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_skeleton_routine,
)
from frontend.falling_text import render_falling_welcome_banner
from utils.currency import extract_item_price_inr, format_inr


def _render_routine_column(title: str, steps: list[dict], client) -> None:
    st.markdown(f"### {title}")
    if not steps:
        st.info("No steps generated yet.")
        return

    for step in steps:
        with st.container(border=True):
            img_path = step.get("image_url") or get_product_image_filename(step.get("category", ""))
            img_uri = get_image_data_uri(img_path) or get_image_data_uri(get_product_image_filename(step.get("category", "")))
            modified_tag = " · Customized" if step.get("is_custom_modified") else ""
            safe_cat = html.escape(str(step["category"]))
            safe_name = html.escape(str(step["product_name"]))
            safe_brand = html.escape(str(step.get("brand") or "Curated Skincare"))
            price_txt = format_product_price(step) or "₹0"
            size_txt = f" · {html.escape(str(step['product_size']))}" if step.get("product_size") else ""
            link_html = ""
            if step.get("product_url") and str(step["product_url"]).startswith(("http://", "https://")):
                link_html = (
                    f' · <a href="{html.escape(str(step["product_url"]), quote=True)}" '
                    f'target="_blank" rel="noopener noreferrer" style="color:#B84C4C;font-weight:600;text-decoration:none;">View &#8599;</a>'
                )

            st.html(
                f'<div class="derma-routine-step-head" style="display:flex;gap:0.9rem;align-items:center;margin-bottom:0.45rem;">'
                f'<img class="derma-routine-step-img" src="{img_uri}" alt="{safe_cat}" style="width:72px;height:72px;border-radius:12px;object-fit:contain;background:#FFFFFF;padding:4px;border:1px solid #E5D9C8;flex-shrink:0;" />'
                f'<div style="min-width:0;">'
                f'<span class="derma-pill-tag">Step {step["step_order"]} · {safe_cat}{modified_tag}</span>'
                f'<div class="derma-routine-step-name" style="font-family:\'Cormorant Garamond\',Georgia,serif;font-size:1.25rem;font-weight:700;color:#150604;line-height:1.15;margin-top:0.2rem;overflow-wrap:break-word;">{safe_name}</div>'
                f'<div style="font-size:0.78rem;color:#6C5850;margin-top:0.15rem;overflow-wrap:break-word;">{safe_brand}{size_txt} · {price_txt}{link_html}</div>'
                f'</div></div>'
            )
            st.write(clean_user_facing_text(step["explanation"]))
            if step.get("ingredients"):
                st.markdown("**Ingredients:** " + ", ".join(step["ingredients"]))
            if step.get("compatibility_notes"):
                st.info(f"Compatibility note: {clean_user_facing_text(step['compatibility_notes'])}")

            if step.get("id") is not None:
                with st.expander("Edit this routine step"):
                    new_name = st.text_input(
                        "Product name",
                        value=step["product_name"],
                        key=f"step_name_{step['id']}",
                    )
                    new_note = st.text_area(
                        "Step note / explanation",
                        value=step["explanation"],
                        key=f"step_expl_{step['id']}",
                    )
                    if st.button("Save Step Changes", key=f"save_step_{step['id']}"):
                        try:
                            client.update_routine_step(
                                step["id"],
                                {"product_name": new_name, "explanation": new_note},
                            )
                            st.success("Routine step updated.")
                            st.rerun()
                        except APIError as exc:
                            handle_api_error(exc)


def render_skincare_routine_page() -> None:
    """Generate, view, and customize AM and PM skincare routines."""
    render_falling_welcome_banner(
        eyebrow="Rituals & Care",
        title="AM & PM Skincare Routine",
        subtitle="Balanced morning and evening regimens checked for active ingredient compatibility.",
        image_uri=get_image_data_uri("banners/banner_skincare_routine.jpg"),
        key="derma_banner_skincare_routine",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Skincare Routine"):
        return

    client = get_api_client()
    with st.container(border=True):
        col_c1, col_c2 = st.columns([1.1, 2], vertical_alignment="bottom")
        with col_c1:
            complexity = st.selectbox("Routine Complexity", ["simple", "standard"])
        with col_c2:
            if st.button("Generate & Save AM/PM Routine", type="primary", use_container_width=True):
                skeleton_gen = st.empty()
                with skeleton_gen.container():
                    render_skeleton_routine()
                try:
                    res = client.generate_routines({"complexity": complexity})
                    st.session_state["last_routine_checks"] = res.get("compatibility_checks", [])
                    skeleton_gen.empty()
                    st.success("AM & PM routines generated and saved.")
                except APIError as exc:
                    skeleton_gen.empty()
                    handle_api_error(exc)

    skeleton_load = st.empty()
    with skeleton_load.container():
        render_skeleton_routine()
    try:
        routine_data = client.get_routines()
    except APIError as exc:
        skeleton_load.empty()
        handle_api_error(exc)
        return
    skeleton_load.empty()

    checks = st.session_state.get("last_routine_checks") or routine_data.get("compatibility_checks", [])
    if checks:
        with st.container(border=True):
            st.markdown("**Ingredient Compatibility Checks**")
            for c in checks:
                st.markdown(f"- {clean_user_facing_text(str(c))}")

    am_col, pm_col = st.columns(2)
    with am_col:
        _render_routine_column("Morning (AM) Ritual", routine_data.get("morning_routine", []), client)
    with pm_col:
        _render_routine_column("Evening (PM) Ritual", routine_data.get("evening_routine", []), client)
