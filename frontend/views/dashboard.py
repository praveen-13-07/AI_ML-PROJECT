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

    # Row 1: Latest Skin Analysis (left) & Daily Routine Preview (right)
    r1_left, r1_right = st.columns([1.0, 1.0], gap="medium", vertical_alignment="top")

    with r1_left:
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

    with r1_right:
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

    # Attribute Scores (full width)
    if latest_detail:
        render_scin_bar_chart(
            latest_detail.get("predictions", []),
            title=f"Latest Scan (#{latest_detail['id']}) Attribute Scores",
        )
    else:
        render_editorial_feature_collage()

    # Your Skin Journey: Primary action cards + compact safety strip
    st.markdown(
        """<style>
.dsj-header {
    margin: 0.85rem 0 0.7rem 0;
}
.dsj-title {
    font-family: 'Cormorant Garamond', 'Newsreader', Georgia, serif;
    font-size: clamp(1.75rem, 2.3vw, 2.15rem);
    font-weight: 600;
    line-height: 1.12;
    letter-spacing: -0.015em;
    color: #49332E;
    margin: 0;
}
.dsj-subtitle {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 0.94rem;
    color: #82736C;
    margin: 0.25rem 0 0 0;
    line-height: 1.45;
}
.st-key-dsj_scan_card,
.st-key-dsj_concierge_card {
    border-radius: 22px !important;
    padding: 1.75rem 1.8rem 1.55rem 1.8rem !important;
    min-height: 258px !important;
    height: 100% !important;
    display: flex !important;
    flex-direction: column !important;
    justify-content: space-between !important;
    gap: 1.15rem !important;
    box-sizing: border-box !important;
    transition: transform 260ms cubic-bezier(0.22, 1, 0.36, 1),
                box-shadow 260ms cubic-bezier(0.22, 1, 0.36, 1),
                border-color 260ms ease !important;
}
.st-key-dsj_scan_card {
    background-color: #B65C59 !important;
    background-image: radial-gradient(90% 90% at 100% 0%, rgba(242, 232, 224, 0.14) 0%, rgba(242, 232, 224, 0) 65%) !important;
    border: 1px solid rgba(242, 232, 224, 0.28) !important;
    box-shadow: 0 12px 28px rgba(73, 51, 46, 0.14) !important;
}
.st-key-dsj_scan_card:hover {
    transform: translateY(-4px) !important;
    box-shadow: 0 20px 38px rgba(73, 51, 46, 0.22) !important;
    border-color: rgba(242, 232, 224, 0.5) !important;
}
.st-key-dsj_concierge_card {
    background-color: #F2E8E0 !important;
    background-image: radial-gradient(90% 90% at 100% 0%, rgba(182, 92, 89, 0.08) 0%, rgba(182, 92, 89, 0) 65%) !important;
    border: 1px solid #D9C5BA !important;
    box-shadow: 0 10px 24px rgba(73, 51, 46, 0.08) !important;
}
.st-key-dsj_concierge_card:hover {
    transform: translateY(-4px) !important;
    box-shadow: 0 18px 34px rgba(73, 51, 46, 0.14) !important;
    border-color: #B65C59 !important;
}
.dsj-card-top {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 0.75rem;
}
.dsj-icon-badge {
    width: 56px;
    height: 56px;
    border-radius: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.dsj-icon-badge::before {
    content: "";
    display: block;
    width: 28px;
    height: 28px;
    background-repeat: no-repeat;
    background-position: center;
    background-size: contain;
}
.dsj-card-primary .dsj-icon-badge {
    background: rgba(242, 232, 224, 0.18);
    border: 1px solid rgba(242, 232, 224, 0.34);
}
.dsj-card-primary .dsj-icon-badge::before {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='28' viewBox='0 0 24 24' fill='none' stroke='%23F2E8E0' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 8V6a2 2 0 0 1 2-2h2'/%3E%3Cpath d='M16 4h2a2 2 0 0 1 2 2v2'/%3E%3Cpath d='M20 16v2a2 2 0 0 1-2 2h-2'/%3E%3Cpath d='M8 20H6a2 2 0 0 1-2-2v-2'/%3E%3Ccircle cx='12' cy='10.5' r='3.2'/%3E%3Cpath d='M7.5 17.5a5 5 0 0 1 9 0'/%3E%3C/svg%3E");
}
.dsj-card-secondary .dsj-icon-badge {
    background: rgba(182, 92, 89, 0.12);
    border: 1px solid rgba(182, 92, 89, 0.25);
}
.dsj-card-secondary .dsj-icon-badge::before {
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='28' viewBox='0 0 24 24' fill='none' stroke='%23B65C59' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3l1.45 4.2L17.5 8.6l-4.05 1.4L12 14.2l-1.45-4.2L6.5 8.6l4.05-1.4L12 3z'/%3E%3Cpath d='M19 14l.8 2.2L22 17l-2.2.8L19 20l-.8-2.2L16 17l2.2-.8L19 14z'/%3E%3Cpath d='M5 15l.6 1.6L7.2 17.2l-1.6.6L5 19.4l-.6-1.6L2.8 17.2l1.6-.6L5 15z'/%3E%3C/svg%3E");
}
.dsj-card-title {
    font-family: 'Cormorant Garamond', 'Newsreader', Georgia, serif;
    font-size: 1.7rem;
    font-weight: 600;
    line-height: 1.12;
    margin: 0;
}
.dsj-card-primary .dsj-card-title {
    color: #F2E8E0 !important;
}
.dsj-card-secondary .dsj-card-title {
    color: #49332E !important;
}
.dsj-card-desc {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    font-size: 0.94rem;
    line-height: 1.5;
    margin: 0.3rem 0 0 0;
    max-width: 420px;
}
.dsj-card-primary .dsj-card-desc {
    color: rgba(242, 232, 224, 0.92) !important;
}
.dsj-card-secondary .dsj-card-desc {
    color: #82736C !important;
}
.st-key-dsj_scan_card .stButton > button,
.st-key-journey_start_scan_btn button {
    background-color: #F2E8E0 !important;
    color: #B65C59 !important;
    border: 1px solid #F2E8E0 !important;
    border-radius: 999px !important;
    min-height: 46px !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    box-shadow: 0 4px 14px rgba(73, 51, 46, 0.14) !important;
    transition: background-color 220ms ease, color 220ms ease, box-shadow 220ms ease, transform 220ms ease !important;
}
.st-key-dsj_scan_card .stButton > button *,
.st-key-journey_start_scan_btn button * {
    color: #B65C59 !important;
}
.st-key-dsj_scan_card .stButton > button:hover,
.st-key-journey_start_scan_btn button:hover {
    background-color: #FFFFFF !important;
    border-color: #FFFFFF !important;
    color: #9C4845 !important;
    box-shadow: 0 8px 20px rgba(73, 51, 46, 0.2) !important;
    transform: translateY(-1px) !important;
}
.st-key-dsj_scan_card .stButton > button:hover *,
.st-key-journey_start_scan_btn button:hover * {
    color: #9C4845 !important;
}
.st-key-dsj_concierge_card .stButton > button,
.st-key-journey_chat_concierge_btn button {
    background-color: #FBF8F3 !important;
    color: #B65C59 !important;
    border: 1.5px solid #B65C59 !important;
    border-radius: 999px !important;
    min-height: 46px !important;
    font-weight: 600 !important;
    letter-spacing: 0.01em !important;
    transition: background-color 220ms ease, color 220ms ease, border-color 220ms ease, transform 220ms ease !important;
}
.st-key-dsj_concierge_card .stButton > button *,
.st-key-journey_chat_concierge_btn button * {
    color: #B65C59 !important;
}
.st-key-dsj_concierge_card .stButton > button:hover,
.st-key-journey_chat_concierge_btn button:hover {
    background-color: #B65C59 !important;
    border-color: #B65C59 !important;
    color: #F2E8E0 !important;
    transform: translateY(-1px) !important;
}
.st-key-dsj_concierge_card .stButton > button:hover *,
.st-key-journey_chat_concierge_btn button:hover * {
    color: #F2E8E0 !important;
}
.dsj-safety-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0.85rem 1.75rem;
    background: rgba(251, 248, 243, 0.9);
    border: 1px solid #D9C5BA;
    border-radius: 16px;
    padding: 0.85rem 1.25rem;
    margin: 0.55rem 0 0.85rem 0;
    box-sizing: border-box;
    width: 100%;
}
.dsj-safety-item {
    display: flex;
    align-items: baseline;
    gap: 0.45rem;
    min-width: 0;
    flex: 1 1 auto;
}
.dsj-safety-item + .dsj-safety-item {
    border-left: 1px solid #D9C5BA;
    padding-left: 1.5rem;
}
.dsj-safety-label {
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #82736C;
    white-space: nowrap;
}
.dsj-safety-value {
    font-size: 0.88rem;
    font-weight: 500;
    color: #49332E;
    word-break: break-word;
}
@media (max-width: 767px) {
    .st-key-dsj_scan_card,
    .st-key-dsj_concierge_card {
        min-height: 0 !important;
        padding: 1.35rem 1.25rem !important;
    }
    .dsj-safety-bar {
        flex-direction: column;
        align-items: flex-start;
        gap: 0.55rem;
        padding: 0.85rem 1rem;
    }
    .dsj-safety-item + .dsj-safety-item {
        border-left: none;
        padding-left: 0;
        border-top: 1px solid rgba(217, 197, 186, 0.7);
        padding-top: 0.55rem;
        width: 100%;
    }
}
</style>""",
        unsafe_allow_html=True,
    )

    st.html(
        '<div class="dsj-header">'
        '<h3 class="dsj-title">Your Skin Journey</h3>'
        '<p class="dsj-subtitle">What would you like to do today?</p>'
        '</div>'
    )

    j_left, j_right = st.columns(2, gap="medium", vertical_alignment="top")
    with j_left:
        with st.container(border=True, key="dsj_scan_card"):
            st.html(
                '<div class="dsj-card-primary dsj-card-top">'
                '<div class="dsj-icon-badge" aria-hidden="true"></div>'
                '<div>'
                '<h4 class="dsj-card-title">New Skin Scan</h4>'
                '<p class="dsj-card-desc">Analyse your skin and discover your personalised skin profile.</p>'
                '</div>'
                '</div>'
            )
            if st.button("Start Skin Analysis", key="journey_start_scan_btn", use_container_width=True):
                _switch_to("skin_analysis")

    with j_right:
        with st.container(border=True, key="dsj_concierge_card"):
            st.html(
                '<div class="dsj-card-secondary dsj-card-top">'
                '<div class="dsj-icon-badge" aria-hidden="true"></div>'
                '<div>'
                '<h4 class="dsj-card-title">Ask Beauty Concierge</h4>'
                '<p class="dsj-card-desc">Get personalised skincare guidance and product recommendations.</p>'
                '</div>'
                '</div>'
            )
            if st.button("Chat with Concierge", key="journey_chat_concierge_btn", use_container_width=True):
                _switch_to("ai_chatbot")

    allergies = clean_user_facing_text(", ".join(prefs.get("allergies") or [])) or "None declared"
    budget_label = format_budget_label(prefs.get("budget_range", "Mid-range"), prefs.get("custom_budget_max"))
    skin_profile_label = str(prefs.get("skin_type_estimate", "Uncertain"))
    st.html(
        f'<div class="dsj-safety-bar" aria-label="Safety and profile summary">'
        f'<div class="dsj-safety-item">'
        f'<span class="dsj-safety-label">Excluded Allergens</span>'
        f'<span class="dsj-safety-value">{html.escape(allergies)}</span>'
        f'</div>'
        f'<div class="dsj-safety-item">'
        f'<span class="dsj-safety-label">Budget</span>'
        f'<span class="dsj-safety-value">{html.escape(budget_label)}</span>'
        f'</div>'
        f'<div class="dsj-safety-item">'
        f'<span class="dsj-safety-label">Skin Profile</span>'
        f'<span class="dsj-safety-value">{html.escape(skin_profile_label)}</span>'
        f'</div>'
        f'</div>'
    )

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
