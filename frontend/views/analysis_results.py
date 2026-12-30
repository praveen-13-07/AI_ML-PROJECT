"""Page 3: FaceTheory-Inspired Visual Skin Analysis Report."""

import pandas as pd
import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    format_analysis_summary,
    format_attribute_name,
    format_product_price,
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_ai_care_recommendations,
    render_attribute_sliders_card,
    render_auth_gate,
    render_circular_score_rings,
    render_cosmetic_disclaimer,
    render_interactive_facial_scanner,
    render_product_showcase_card,
    render_skeleton_analysis_report,
)
from frontend.falling_text import render_falling_welcome_banner


def _switch_to(ref_key: str) -> None:
    target = st.session_state.get("page_refs", {}).get(ref_key)
    if target is not None:
        st.switch_page(target)


def render_analysis_results_page() -> None:
    """Render the visual Skin Intelligence Report with score rings, facial card, and products."""
    render_falling_welcome_banner(
        eyebrow="Comprehensive Skin Report",
        title="Your Skin Intelligence Report",
        subtitle="Visual breakdown of your observable skin attributes, care priorities, and matched formulas.",
        image_uri=get_image_data_uri("banners/banner_analysis_results.jpg"),
        key="derma_banner_analysis_results",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Analysis Results"):
        return

    client = get_api_client()
    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_skeleton_analysis_report()

    try:
        history = client.get_analysis_history()
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return

    items = sorted(
        history.get("items", []),
        key=lambda it: (str(it.get("created_at", "")), int(it.get("id", 0))),
        reverse=True,
    )
    if not items:
        skeleton_slot.empty()
        st.html(
            '<div class="derma-notice-card">'
            '<strong>No skin scans recorded yet</strong><br/>'
            'Upload a daylight facial photo on the Skin Analysis studio page to generate your visual skin report.'
            '</div>'
        )
        if st.button("Go to Skin Analysis", type="primary"):
            _switch_to("skin_analysis")
        return

    option_map = {
        f"Scan #{it['id']} — {it['created_at'][:10]} ({it['created_at'][11:16]})": it["id"]
        for it in items
    }
    labels = list(option_map.keys())
    default_id = st.session_state.get("selected_analysis_id", items[0]["id"])
    default_idx = next(
        (i for i, lbl in enumerate(labels) if option_map[lbl] == default_id), 0
    )

    col_sel, col_meta = st.columns([1.4, 1], gap="medium", vertical_alignment="bottom")
    with col_sel:
        selected_label = st.selectbox("Select scan report", labels, index=default_idx)
    selected_id = option_map[selected_label]
    st.session_state["selected_analysis_id"] = selected_id

    try:
        detail = client.get_analysis_detail(selected_id)
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return

    rec_items: list[dict] = []
    try:
        rec_hist = client.get_recommendation_history()
        rec_items = rec_hist.get("items", [])
    except APIError:
        rec_items = []

    catalog_fallback: list[dict] = []
    if not rec_items:
        try:
            catalog_fallback = client.get_products().get("items", [])[:3]
        except APIError:
            catalog_fallback = []

    skeleton_slot.empty()

    with col_meta:
        storage_txt = "Photo saved privately" if detail["image_stored"] else "Analyzed in memory only"
        st.caption(f"Recorded {detail['created_at'][:10]} · {storage_txt}")

    predictions = detail.get("predictions", [])
    elevated_labels = [
        format_attribute_name(p["concern_name"])
        for p in predictions
        if p.get("is_detected") and p["concern_name"] != "textures_flat"
    ]

    # --- Full-Width Skin Overview Score Rings ---
    render_circular_score_rings(predictions)

    # --- Balanced Visual Row: Interactive AI Facial Scanner (Left) + Attribute Breakdown (Right) ---
    col_face, col_report = st.columns([1.0, 1.15], gap="medium", vertical_alignment="center")

    with col_face:
        session_imgs = st.session_state.get("analysis_images") or {}
        session_boxes = st.session_state.get("analysis_face_boxes") or {}
        render_interactive_facial_scanner(
            predictions=predictions,
            face_image_uri=session_imgs.get(selected_id),
            face_box=session_boxes.get(selected_id),
            scan_id=detail["id"],
            recorded_at=str(detail.get("created_at", "")),
            image_stored=bool(detail.get("image_stored", False)),
            summary_text=format_analysis_summary(detail),
            animate_scan=True,
        )

    with col_report:
        render_attribute_sliders_card(predictions)

    # --- AI Care Recommendations ---
    render_ai_care_recommendations(predictions)

    # --- Recommended Skincare Products (actual backend data) ---
    display_products = rec_items[:3] if rec_items else catalog_fallback
    if display_products:
        st.markdown("### Recommended Products for Your Skin")
        p_cols = st.columns(min(len(display_products), 3), gap="medium")
        for col, item in zip(p_cols, display_products):
            with col:
                title = item.get("title") or item.get("product_name") or item.get("name") or "Recommended Formula"
                price_txt = format_product_price(item)
                rationale = (
                    item.get("rationale")
                    or item.get("explanation")
                    or item.get("notes")
                    or ""
                )
                render_product_showcase_card(
                    title=title,
                    brand=item.get("brand") or "Curated Skincare",
                    category=item.get("category", "Serum"),
                    price_txt=price_txt,
                    rationale=rationale,
                    ingredients=item.get("ingredients") or [],
                    usage=item.get("usage_instructions") or "",
                    score=float(item["score"]) if item.get("score") is not None else None,
                    image_url=item.get("image_url") or "",
                    product_size=item.get("product_size") or "",
                    rating=item.get("rating"),
                    product_url=item.get("product_url") or "",
                )

    c_act1, c_act2 = st.columns(2, gap="medium")
    with c_act1:
        if st.button("View Personalized Recommendations", type="primary", use_container_width=True):
            _switch_to("recommendations")
    with c_act2:
        if st.button("Open AM & PM Routine Plan", use_container_width=True):
            _switch_to("skincare_routine")

    # --- Optional Previous Scan Comparison ---
    with st.expander("Compare With Earlier Scan"):
        if len(items) >= 2:
            other_labels = [lbl for lbl in labels if option_map[lbl] != selected_id]
            compare_label = st.selectbox("Compare against earlier scan", other_labels)
            compare_id = option_map[compare_label]
            try:
                other_detail = client.get_analysis_detail(compare_id)
                cur_map = {p["concern_name"]: p["probability"] for p in predictions}
                prev_map = {p["concern_name"]: p["probability"] for p in other_detail.get("predictions", [])}
                comp_rows = [
                    {
                        "Attribute": format_attribute_name(k),
                        f"Scan #{compare_id}": f"{int(round(prev_map.get(k, 0.0) * 100))}%",
                        f"Scan #{selected_id}": f"{int(round(cur_val * 100))}%",
                        "Change (pts)": round((cur_val - prev_map.get(k, 0.0)) * 100, 1),
                    }
                    for k, cur_val in cur_map.items()
                ]
                st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)
            except APIError as exc:
                handle_api_error(exc)
        else:
            st.caption("Record a second skin scan to unlock side-by-side scan comparisons.")
