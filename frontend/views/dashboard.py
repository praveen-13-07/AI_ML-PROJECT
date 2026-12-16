"""Page 1: DermaAI Luxury Skincare Landing Page & Personalized Dashboard."""

import html

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    clean_user_facing_text,
    format_analysis_summary,
    format_attribute_name,
    format_product_price,
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_auth_gate,
    render_circular_score_rings,
    render_cosmetic_disclaimer,
    render_editorial_feature_collage,
    render_metric_card,
    render_page_header,
    render_product_showcase_card,
    render_routine_preview_card,
    render_scin_bar_chart,
    render_skeleton_dashboard,
)
from frontend.falling_text import render_falling_welcome_banner
from utils.currency import format_budget_label


def _switch_to(ref_key: str) -> None:
    target = st.session_state.get("page_refs", {}).get(ref_key)
    if target is not None:
        st.switch_page(target)


def _format_scan_timestamp(raw_ts: str) -> str:
    """Format an ISO-8601 timestamp into a readable date and time string."""
    if not raw_ts:
        return "Recently"
    clean = str(raw_ts).replace("T", " ")
    if len(clean) >= 16:
        return f"{clean[:10]} · {clean[11:16]} UTC"
    return clean[:10]


def render_dashboard_page() -> None:
    """Render the authenticated personalized DermaAI skin studio dashboard."""
    if not render_auth_gate("Dashboard"):
        return

    user = st.session_state.get("auth_user") or {}
    client = get_api_client()

    # --- Signed-In Luxury Editorial Dashboard ---
    flash_msg = st.session_state.pop("auth_flash_message", None)
    if flash_msg:
        st.toast(flash_msg)

    greeting = f"Welcome back, {user.get('full_name') or user.get('username')}"
    render_falling_welcome_banner(
        eyebrow="YOUR SKIN RITUAL",
        title=greeting,
        subtitle="Your personalized skin attribute overview, allergy-safe formulations, and daily AM/PM plan.",
        image_uri=get_image_data_uri("hero_model.jpg"),
    )
    render_cosmetic_disclaimer()

    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_skeleton_dashboard()

    try:
        history = client.get_analysis_history()
        prefs = client.get_preferences()
        recs = client.get_recommendation_history()
        routines = client.get_routines()

        hist_items = sorted(
            history.get("items", []),
            key=lambda it: (str(it.get("created_at", "")), int(it.get("id", 0))),
            reverse=True,
        )
        latest_detail = None
        if hist_items:
            latest_id = int(hist_items[0]["id"])
            latest_detail = client.get_analysis_detail(latest_id)
            st.session_state["last_analysis"] = latest_detail
            if st.session_state.get("selected_analysis_id") not in {int(it["id"]) for it in hist_items}:
                st.session_state["selected_analysis_id"] = latest_id
        else:
            st.session_state.pop("last_analysis", None)
            st.session_state.pop("selected_analysis_id", None)
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return

    skeleton_slot.empty()

    rec_items = recs.get("items", [])
    am_steps = routines.get("morning_routine", [])
    pm_steps = routines.get("evening_routine", [])

    m1, m2, m3, m4 = st.columns(4, gap="medium")
    with m1:
        render_metric_card("Saved Scans", str(len(hist_items)), "Facial assessments")
    with m2:
        render_metric_card(
            "Skin Profile",
            prefs.get("skin_type_estimate", "Uncertain"),
            "Self-reported survey",
        )
    with m3:
        render_metric_card(
            "Product Matches",
            str(len(rec_items)),
            format_budget_label(prefs.get("budget_range", "Mid-range"), prefs.get("custom_budget_max")),
        )
    with m4:
        render_metric_card(
            "Daily Ritual",
            f"{len(am_steps)} AM / {len(pm_steps)} PM",
            "Active-checked steps",
        )

    if latest_detail:
        latest_ts = _format_scan_timestamp(latest_detail.get("created_at", ""))
        render_circular_score_rings(
            latest_detail.get("predictions", []),
            title=f"Latest Skin Overview · Scan #{latest_detail['id']} ({latest_ts})",
        )

    c_left, c_right = st.columns([1.08, 1.0], gap="medium", vertical_alignment="top")

    with c_left:
        with st.container(border=True):
            st.markdown("### Latest Skin Analysis")
            if latest_detail:
                preds = latest_detail.get("predictions", [])
                elevated = [
                    format_attribute_name(p["concern_name"])
                    for p in preds
                    if p.get("is_detected") and p["concern_name"] != "textures_flat"
                ]
                st.caption(f"Scan #{latest_detail['id']} · {_format_scan_timestamp(latest_detail.get('created_at', ''))}")
                st.write(format_analysis_summary(latest_detail))
                if elevated:
                    tags_html = "".join(
                        f'<span class="derma-pill-accent">{html.escape(lbl)}</span>' for lbl in elevated
                    )
                    st.html(f"<div>{tags_html}</div>")
                else:
                    st.html('<div><span class="derma-pill-sage">All surface attributes balanced</span></div>')
                if st.button("Open Detailed Results", use_container_width=True):
                    st.session_state["selected_analysis_id"] = latest_detail["id"]
                    _switch_to("analysis_results")
            else:
                st.info("No scans recorded yet. Upload a facial photo to unlock personalized insights.")
                if st.button("Run Skin Analysis", type="primary", use_container_width=True):
                    _switch_to("skin_analysis")

        if latest_detail:
            render_scin_bar_chart(
                latest_detail.get("predictions", []),
                title=f"Latest Scan (#{latest_detail['id']}) Attribute Scores",
            )
        else:
            render_editorial_feature_collage()

    with c_right:
        if am_steps or pm_steps:
            render_routine_preview_card(am_steps, pm_steps)
            if st.button("Manage Full Routine", use_container_width=True):
                _switch_to("skincare_routine")
        else:
            with st.container(border=True):
                st.markdown("### AM & PM Routine Preview")
                st.info("Generate a compatible morning and evening skincare routine.")
                if st.button("Open Routine Planner", type="primary", use_container_width=True):
                    _switch_to("skincare_routine")

        with st.container(border=True):
            st.markdown("### Quick Actions & Safety")
            allergies = clean_user_facing_text(", ".join(prefs.get("allergies") or [])) or "None declared"
            st.markdown(f"**Excluded Allergens:** {allergies}")
            q1, q2 = st.columns(2)
            with q1:
                if st.button("New Skin Scan", use_container_width=True):
                    _switch_to("skin_analysis")
            with q2:
                if st.button("Ask Beauty Concierge", use_container_width=True):
                    _switch_to("ai_chatbot")

    if rec_items:
        st.markdown("### Recommended Formulas for You")
        r_cols = st.columns(min(len(rec_items[:3]), 3), gap="medium")
        for col, item in zip(r_cols, rec_items[:3]):
            with col:
                title = item.get("title") or item.get("product_name") or "Recommended Formula"
                price_info = format_product_price(item)
                render_product_showcase_card(
                    title=title,
                    brand=item.get("brand") or "Curated Skincare",
                    category=item.get("category", "Serum"),
                    price_txt=price_info,
                    rationale=item.get("rationale") or item.get("explanation") or "",
                    ingredients=item.get("ingredients") or [],
                    score=float(item["score"]) if item.get("score") is not None else None,
                    image_url=item.get("image_url") or "",
                    product_size=item.get("product_size") or "",
                    rating=item.get("rating"),
                    product_url=item.get("product_url") or "",
                )
        if st.button("View All Product Matches", use_container_width=True):
            _switch_to("recommendations")
    else:
        with st.container(border=True):
            st.markdown("### Personalized Product Matches")
            st.info("Generate allergy-safe skincare product matches tailored to your profile.")
            if st.button("Generate Recommendations", type="primary", use_container_width=True):
                _switch_to("recommendations")
