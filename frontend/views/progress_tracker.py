"""Page 9: Visual Skin Progress Tracker & Before/After Comparisons."""

from datetime import date
import html
from typing import Any

import pandas as pd
import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    ATTRIBUTE_LABELS,
    clean_user_facing_text,
    format_attribute_name,
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_skeleton_progress_tracker,
)
from frontend.falling_text import render_falling_welcome_banner


_POSITIVE_ATTRIBUTES = {"textures_flat", "flat"}
_CHANGE_THRESHOLD_PTS = 1.0


def _switch_to(ref_key: str) -> None:
    target = st.session_state.get("page_refs", {}).get(ref_key)
    if target is not None:
        st.switch_page(target)


def _inject_progress_tracker_css() -> None:
    """Inject scoped, warm-skincare styles for the Progress Tracker view."""
    st.markdown(
        """<style>
.pt-section-head {
    margin: 0.75rem 0 0.45rem 0;
}
.pt-section-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.68rem;
    font-weight: 700;
    color: var(--derma-brown);
    line-height: 1.15;
    margin: 0 0 0.18rem 0;
}
.pt-section-sub {
    font-size: 0.88rem;
    color: #6A5A53;
    margin: 0;
    line-height: 1.45;
}

/* 1. Overview KPI cards */
.pt-overview-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.85rem;
    margin: 0.45rem 0 0.9rem 0;
    width: 100%;
    box-sizing: border-box;
}
@media (max-width: 1024px) {
    .pt-overview-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 640px) {
    .pt-overview-grid { grid-template-columns: 1fr; }
}
.pt-kpi-card {
    background: var(--derma-white);
    border: 1px solid var(--derma-border);
    border-radius: 18px;
    padding: 1.05rem 1.15rem;
    box-shadow: 0 4px 18px rgba(73, 51, 46, 0.06);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 0.45rem;
    min-height: 126px;
    box-sizing: border-box;
}
.pt-kpi-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
}
.pt-kpi-label {
    font-size: 0.73rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #65534B;
}
.pt-kpi-icon {
    width: 32px;
    height: 32px;
    border-radius: 999px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}
.pt-kpi-value {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.85rem;
    font-weight: 700;
    color: var(--derma-brown);
    line-height: 1.1;
}
.pt-kpi-desc {
    font-size: 0.81rem;
    color: #6A5A53;
    line-height: 1.38;
}

/* 2. Skin Insights card */
.pt-insights-card {
    background: linear-gradient(135deg, #FBF8F3 0%, #EEE3D9 100%);
    border: 1px solid var(--derma-border);
    border-left: 4px solid #5E8068;
    border-radius: 18px;
    padding: 1.05rem 1.2rem;
    box-shadow: 0 6px 20px rgba(64, 48, 43, 0.065);
    margin: 0.25rem 0 0.7rem 0;
}
.pt-insights-head {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin-bottom: 0.65rem;
}
.pt-insights-title {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.4rem;
    font-weight: 700;
    color: var(--derma-brown);
    margin: 0;
}
.pt-insight-list {
    display: flex;
    flex-direction: column;
    gap: 0.48rem;
}
.pt-insight-row {
    display: flex;
    align-items: flex-start;
    gap: 0.6rem;
    font-size: 0.9rem;
    line-height: 1.48;
    color: var(--derma-ink);
}
.pt-insight-dot {
    width: 8px;
    height: 8px;
    border-radius: 999px;
    margin-top: 0.42rem;
    flex-shrink: 0;
}

/* 3. Attribute comparison cards */
.pt-attr-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.9rem;
    margin: 0.4rem 0 0.95rem 0;
    width: 100%;
    box-sizing: border-box;
}
@media (max-width: 860px) {
    .pt-attr-grid { grid-template-columns: 1fr; }
}
.pt-attr-card {
    background: var(--derma-white);
    border: 1px solid var(--derma-border);
    border-radius: 18px;
    padding: 1.1rem 1.2rem;
    box-shadow: 0 4px 18px rgba(73, 51, 46, 0.06);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 0.75rem;
    box-sizing: border-box;
}
.pt-attr-head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.75rem;
}
.pt-attr-name {
    font-size: 0.98rem;
    font-weight: 700;
    color: #40302B;
    line-height: 1.25;
}
.pt-attr-expl {
    font-size: 0.79rem;
    color: #65534B;
    line-height: 1.38;
    margin-top: 0.16rem;
}
.pt-status-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.3rem;
    border-radius: 999px;
    padding: 0.24rem 0.7rem;
    font-size: 0.73rem;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
}
.pt-status-improving {
    background: #E9F0EA;
    color: #3D5C47;
    border: 1px solid #C8DBC9;
}
.pt-status-stable {
    background: var(--derma-cream);
    color: #6A5A53;
    border: 1px solid var(--derma-border);
}
.pt-status-attention {
    background: var(--derma-rose-soft);
    color: #8F4840;
    border: 1px solid var(--derma-rose);
}
.pt-bars-stack {
    display: flex;
    flex-direction: column;
    gap: 0.52rem;
    background: var(--derma-ivory);
    border: 1px solid var(--derma-beige);
    border-radius: 13px;
    padding: 0.75rem 0.85rem;
}
.pt-bar-meta {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    font-size: 0.79rem;
    margin-bottom: 0.24rem;
}
.pt-bar-lbl {
    color: #65534B;
    font-weight: 600;
}
.pt-bar-lbl-strong {
    color: #40302B;
    font-weight: 700;
}
.pt-bar-val {
    font-weight: 700;
    color: #40302B;
}
.pt-bar-track {
    width: 100%;
    height: 9px;
    border-radius: 999px;
    background: #EAE0D2;
    overflow: hidden;
}
.pt-bar-fill {
    height: 100%;
    border-radius: 999px;
}
.pt-attr-foot {
    font-size: 0.81rem;
    color: #4A3B35;
    line-height: 1.4;
}

/* 4. Scan History Timeline cards */
.pt-timeline-card-head {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 0.65rem;
    margin-bottom: 0.45rem;
}
.pt-timeline-title-wrap {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}
.pt-timeline-scan {
    font-family: 'Cormorant Garamond', Georgia, serif;
    font-size: 1.32rem;
    font-weight: 700;
    color: #40302B;
    line-height: 1.1;
}
.pt-timeline-date {
    font-size: 0.82rem;
    font-weight: 600;
    color: #65534B;
}
.pt-timeline-changes {
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem;
    margin: 0.35rem 0 0.2rem 0;
}
</style>""",
        unsafe_allow_html=True,
    )


def _format_scan_date(raw_ts: str) -> str:
    """Format an ISO timestamp into a friendly readable date."""
    if not raw_ts:
        return "Unknown date"
    try:
        dt = pd.to_datetime(raw_ts)
        return dt.strftime("%b %d, %Y · %H:%M")
    except Exception:
        return str(raw_ts)[:10]


def _format_short_date(raw_ts: str) -> str:
    """Format an ISO timestamp into a short calendar date."""
    if not raw_ts:
        return "Unknown"
    try:
        return pd.to_datetime(raw_ts).strftime("%b %d, %Y")
    except Exception:
        return str(raw_ts)[:10]


def _evaluate_attribute_change(key: str, prev_val: float, latest_val: float) -> dict[str, Any]:
    """Evaluate honest attribute progress between two snapshots using attribute polarity."""
    prev_pct = int(round(max(0.0, min(1.0, float(prev_val))) * 100))
    latest_pct = int(round(max(0.0, min(1.0, float(latest_val))) * 100))
    diff_pts = round((float(latest_val) - float(prev_val)) * 100, 1)
    abs_diff = int(round(abs(diff_pts)))
    is_positive = key.strip().lower() in _POSITIVE_ATTRIBUTES
    label = format_attribute_name(key)

    if abs(diff_pts) < _CHANGE_THRESHOLD_PTS:
        status = "Stable"
    elif is_positive:
        status = "Improving" if diff_pts > 0 else "Needs Attention"
    else:
        status = "Improving" if diff_pts < 0 else "Needs Attention"

    if status == "Stable":
        summary = f"Remained steady around {latest_pct}%."
    elif is_positive:
        if status == "Improving":
            summary = f"Increased by {abs_diff} pts (from {prev_pct}% to {latest_pct}%) — smoother surface."
        else:
            summary = f"Decreased by {abs_diff} pts (from {prev_pct}% to {latest_pct}%) — needs gentle hydration."
    else:
        if status == "Improving":
            summary = f"Reduced by {abs_diff} pts (from {prev_pct}% to {latest_pct}%) — calmer reading."
        else:
            summary = f"Increased by {abs_diff} pts (from {prev_pct}% to {latest_pct}%) — worth extra care."

    return {
        "key": key,
        "label": label,
        "explanation": ATTRIBUTE_LABELS.get(key.strip().lower(), {}).get("explanation", ""),
        "prev_pct": prev_pct,
        "latest_pct": latest_pct,
        "diff_pts": diff_pts,
        "abs_diff": abs_diff,
        "is_positive": is_positive,
        "status": status,
        "summary": summary,
    }


def _compute_evaluations(earliest: dict[str, Any], latest: dict[str, Any]) -> list[dict[str, Any]]:
    """Compute attribute-by-attribute comparisons for attributes present in both scans."""
    e_metrics = earliest.get("metrics") or {}
    l_metrics = latest.get("metrics") or {}
    evaluations: list[dict[str, Any]] = []
    for key, l_val in l_metrics.items():
        if key not in e_metrics:
            continue
        evaluations.append(_evaluate_attribute_change(key, float(e_metrics[key]), float(l_val)))
    return evaluations


def _svg_icon(kind: str, color: str) -> str:
    """Return a clean, minimal skincare-themed inline SVG icon."""
    if kind == "scans":
        return (
            f'<svg width="17" height="17" viewBox="0 0 24 24" fill="none">'
            f'<rect x="3" y="5" width="18" height="14" rx="4" stroke="{color}" stroke-width="1.8"/>'
            f'<circle cx="12" cy="12" r="3.2" stroke="{color}" stroke-width="1.8"/>'
            f'</svg>'
        )
    if kind == "sparkle":
        return (
            f'<svg width="17" height="17" viewBox="0 0 24 24" fill="none">'
            f'<path d="M12 3L14.3 9.7L21 12L14.3 14.3L12 21L9.7 14.3L3 12L9.7 9.7L12 3Z" '
            f'stroke="{color}" stroke-width="1.8" stroke-linejoin="round"/>'
            f'</svg>'
        )
    if kind == "leaf":
        return (
            f'<svg width="17" height="17" viewBox="0 0 24 24" fill="none">'
            f'<path d="M19 5C11 5 6 9.5 6 16.5C6 17.6 6.9 18.5 8 18.5C15 18.5 19 13.5 19 5Z" '
            f'stroke="{color}" stroke-width="1.8" stroke-linejoin="round"/>'
            f'<path d="M6 18.5C8.5 15.5 11.5 12.5 15 10" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>'
            f'</svg>'
        )
    return (
        f'<svg width="17" height="17" viewBox="0 0 24 24" fill="none">'
        f'<path d="M12 3.5C12 3.5 17.5 9.6 17.5 13.9C17.5 16.9 15 19.5 12 19.5C9 19.5 6.5 16.9 6.5 13.9C6.5 9.6 12 3.5 12 3.5Z" '
        f'stroke="{color}" stroke-width="1.8" stroke-linejoin="round"/>'
        f'</svg>'
    )


def _render_progress_overview(filtered: list[dict[str, Any]], evaluations: list[dict[str, Any]]) -> None:
    """Render the 4-card skincare Progress Overview from real scan data."""
    total_scans = len(filtered)
    improving = [ev for ev in evaluations if ev["status"] == "Improving"]
    attention = [ev for ev in evaluations if ev["status"] == "Needs Attention"]
    stable = [ev for ev in evaluations if ev["status"] == "Stable"]

    imp_count = len(improving)
    att_count = len(attention)
    total_attrs = len(evaluations)

    if total_attrs == 0:
        overall_label = "Recorded"
        overall_desc = "Scans saved in your timeline."
        overall_bg, overall_fg = "#EEE3D9", "#65534B"
    elif imp_count > att_count and imp_count > 0:
        overall_label = "Improving"
        overall_desc = f"{imp_count} of {total_attrs} skin areas trending better."
        overall_bg, overall_fg = "#E9F0EA", "#3D5C47"
    elif att_count > imp_count:
        overall_label = "Needs Focus"
        overall_desc = f"{att_count} of {total_attrs} areas need extra care."
        overall_bg, overall_fg = "#F2E4E0", "#8F4840"
    elif imp_count == 0 and att_count == 0:
        overall_label = "Stable"
        overall_desc = f"All {len(stable)} tracked areas held steady."
        overall_bg, overall_fg = "#EEE3D9", "#65534B"
    else:
        overall_label = "Balanced Mix"
        overall_desc = f"{imp_count} improving, {att_count} needing attention."
        overall_bg, overall_fg = "#EEE3D9", "#40302B"

    earliest_date = _format_short_date(filtered[0].get("recorded_at", ""))
    latest_date = _format_short_date(filtered[-1].get("recorded_at", ""))
    scans_desc = f"From {earliest_date} to {latest_date}"

    if improving:
        imp_names = ", ".join(ev["label"] for ev in improving[:2])
        if imp_count > 2:
            imp_names += f" +{imp_count - 2} more"
        imp_desc = imp_names
    else:
        imp_desc = "Keep tracking to spot positive shifts."

    if attention:
        att_names = ", ".join(ev["label"] for ev in attention[:2])
        if att_count > 2:
            att_names += f" +{att_count - 2} more"
        att_desc = att_names
        att_bg, att_fg = "#F2E4E0", "#8F4840"
    else:
        att_desc = "All tracked areas look steady or better."
        att_bg, att_fg = "#E9F0EA", "#3D5C47"

    cards = [
        {
            "label": "Total Skin Scans",
            "value": str(total_scans),
            "desc": scans_desc,
            "icon": _svg_icon("scans", "#40302B"),
            "icon_bg": "#F4E6E3",
        },
        {
            "label": "Overall Skin Progress",
            "value": overall_label,
            "desc": overall_desc,
            "icon": _svg_icon("sparkle", overall_fg),
            "icon_bg": overall_bg,
        },
        {
            "label": "Improving Skin Areas",
            "value": str(imp_count),
            "desc": imp_desc,
            "icon": _svg_icon("leaf", "#3D5C47"),
            "icon_bg": "#E9F0EA",
        },
        {
            "label": "Areas Needing Attention",
            "value": str(att_count),
            "desc": att_desc,
            "icon": _svg_icon("droplet", att_fg),
            "icon_bg": att_bg,
        },
    ]

    cards_html = []
    for c in cards:
        cards_html.append(
            f'<div class="pt-kpi-card">'
            f'<div class="pt-kpi-top">'
            f'<span class="pt-kpi-label">{html.escape(c["label"])}</span>'
            f'<span class="pt-kpi-icon" style="background:{c["icon_bg"]};" aria-hidden="true">{c["icon"]}</span>'
            f'</div>'
            f'<div class="pt-kpi-value">{html.escape(c["value"])}</div>'
            f'<div class="pt-kpi-desc">{html.escape(c["desc"])}</div>'
            f'</div>'
        )

    st.html(
        f'<div class="pt-section-head">'
        f'<div class="pt-section-title">Progress Overview</div>'
        f'<div class="pt-section-sub">Comparing Scan #{int(filtered[0]["analysis_id"])} ({html.escape(earliest_date)}) '
        f'with your latest Scan #{int(filtered[-1]["analysis_id"])} ({html.escape(latest_date)}).</div>'
        f'</div>'
        f'<div class="pt-overview-grid">{"".join(cards_html)}</div>'
    )


def _generate_dynamic_insights(
    filtered: list[dict[str, Any]],
    evaluations: list[dict[str, Any]],
) -> list[tuple[str, str]]:
    """Build plain-language skincare insights strictly from actual stored scan comparisons."""
    insights: list[tuple[str, str]] = []
    improving = [ev for ev in evaluations if ev["status"] == "Improving"]
    stable = [ev for ev in evaluations if ev["status"] == "Stable"]
    attention = [ev for ev in evaluations if ev["status"] == "Needs Attention"]

    if len(improving) == 1:
        ev = improving[0]
        insights.append(
            (
                "#5E8068",
                f"Your {ev['label'].lower()} is showing improvement, moving from {ev['prev_pct']}% to {ev['latest_pct']}%.",
            )
        )
    elif len(improving) > 1:
        names = ", ".join(ev["label"].lower() for ev in improving[:-1]) + f" and {improving[-1]['label'].lower()}"
        insights.append(
            (
                "#5E8068",
                f"Your {names} are showing positive improvement since your earlier scan.",
            )
        )

    if len(stable) == 1:
        ev = stable[0]
        insights.append(
            (
                "#B69B6D",
                f"Your {ev['label'].lower()} score has remained stable around {ev['latest_pct']}%.",
            )
        )
    elif len(stable) > 1:
        if any(ev["is_positive"] for ev in stable):
            pos = next(ev for ev in stable if ev["is_positive"])
            others = [ev["label"].lower() for ev in stable if ev["key"] != pos["key"]]
            insights.append(
                (
                    "#B69B6D",
                    f"Your {pos['label'].lower()} score has remained stable ({pos['latest_pct']}%), along with {', '.join(others)}.",
                )
            )
        else:
            names = ", ".join(ev["label"].lower() for ev in stable)
            insights.append(
                ("#B69B6D", f"Readings for {names} have remained stable between scans.")
            )

    if len(attention) == 1:
        ev = attention[0]
        insights.append(
            (
                "#A95E55",
                f"{ev['label']} needs more attention, shifting from {ev['prev_pct']}% to {ev['latest_pct']}%.",
            )
        )
    elif len(attention) > 1:
        names = ", ".join(ev["label"].lower() for ev in attention[:-1]) + f" and {attention[-1]['label'].lower()}"
        insights.append(
            (
                "#A95E55",
                f"Areas needing more attention: {names} rose compared with your earlier scan.",
            )
        )

    try:
        d_start = pd.to_datetime(filtered[0]["recorded_at"]).date()
        d_end = pd.to_datetime(filtered[-1]["recorded_at"]).date()
        day_span = max(0, (d_end - d_start).days)
    except Exception:
        day_span = 0

    if day_span >= 1:
        span_note = f" over {day_span} day{'s' if day_span != 1 else ''}"
    else:
        span_note = ""

    insights.append(
        (
            "#65534B",
            f"Based on {len(filtered)} recorded scans{span_note}, keep following your skincare routine to track future changes.",
        )
    )
    return insights


def _render_skin_insights(filtered: list[dict[str, Any]], evaluations: list[dict[str, Any]]) -> None:
    """Render the dynamic, human-readable Skin Insights card."""
    insights = _generate_dynamic_insights(filtered, evaluations)
    rows_html = "".join(
        f'<div class="pt-insight-row">'
        f'<span class="pt-insight-dot" style="background:{dot_color};" aria-hidden="true"></span>'
        f'<span>{html.escape(text)}</span>'
        f'</div>'
        for dot_color, text in insights
    )
    icon = _svg_icon("leaf", "#3D5C47")
    st.html(
        f'<div class="pt-insights-card">'
        f'<div class="pt-insights-head">'
        f'<span class="pt-kpi-icon" style="background:#E9F0EA;" aria-hidden="true">{icon}</span>'
        f'<div class="pt-insights-title">Skin Insights</div>'
        f'</div>'
        f'<div class="pt-insight-list">{rows_html}</div>'
        f'</div>'
    )


def _render_before_after_cards(earliest: dict[str, Any], latest: dict[str, Any], hist_map: dict[int, dict]) -> None:
    """Render Before & After scan comparison cards using actual scan metadata."""
    session_imgs = st.session_state.get("analysis_images") or {}
    fallback_uri = get_image_data_uri("skin_texture_macro.jpg")

    e_id = earliest["analysis_id"]
    l_id = latest["analysis_id"]
    e_img = session_imgs.get(e_id) or fallback_uri
    l_img = session_imgs.get(l_id) or fallback_uri

    e_stored = (hist_map.get(e_id) or {}).get("image_stored", False)
    l_stored = (hist_map.get(l_id) or {}).get("image_stored", False)

    e_note = "Uploaded facial photo" if e_id in session_imgs else ("Saved scan record" if e_stored else "Privacy mode (scores only)")
    l_note = "Uploaded facial photo" if l_id in session_imgs else ("Saved scan record" if l_stored else "Privacy mode (scores only)")

    st.html(
        '<div class="pt-section-head">'
        '<div class="pt-section-title">Visual Scan Comparison</div>'
        '<div class="pt-section-sub">Your earlier reference scan alongside your most recent check-in.</div>'
        '</div>'
    )

    c_before, c_after = st.columns(2)
    with c_before:
        st.html(
            f'<div class="ft-face-frame">'
            f'<div style="position:relative;">'
            f'<img src="{e_img}" alt="Before scan" style="width:100%;height:210px;object-fit:cover;object-position:center 20%;display:block;" />'
            f'<span style="position:absolute;top:0.75rem;left:0.75rem;background:rgba(21,6,4,0.75);color:#FFFFFF;padding:0.22rem 0.7rem;border-radius:999px;font-size:0.7rem;font-weight:700;letter-spacing:0.06em;">EARLIER</span>'
            f'</div>'
            f'<div style="padding:0.8rem 1rem;background:var(--derma-white);">'
            f'<div style="font-weight:700;color:var(--derma-brown);">Scan #{e_id} · {html.escape(_format_short_date(earliest.get("recorded_at", "")))}</div>'
            f'<div style="font-size:0.8rem;color:#6A5A53;">{e_note} · {earliest["detected_count"]} focus areas</div>'
            f'</div></div>'
        )
    with c_after:
        st.html(
            f'<div class="ft-face-frame">'
            f'<div style="position:relative;">'
            f'<img src="{l_img}" alt="After scan" style="width:100%;height:210px;object-fit:cover;object-position:center 20%;display:block;" />'
            f'<span style="position:absolute;top:0.75rem;left:0.75rem;background:#5E8068;color:#FFFFFF;padding:0.22rem 0.7rem;border-radius:999px;font-size:0.7rem;font-weight:700;letter-spacing:0.06em;">LATEST</span>'
            f'</div>'
            f'<div style="padding:0.8rem 1rem;background:var(--derma-white);">'
            f'<div style="font-weight:700;color:var(--derma-brown);">Scan #{l_id} · {html.escape(_format_short_date(latest.get("recorded_at", "")))}</div>'
            f'<div style="font-size:0.8rem;color:#6A5A53;">{l_note} · {latest["detected_count"]} focus areas</div>'
            f'</div></div>'
        )


def _render_attribute_progress_cards(
    earliest: dict[str, Any],
    latest: dict[str, Any],
    evaluations: list[dict[str, Any]],
    total_in_range: int,
) -> None:
    """Render clean, non-mathematical visual progress bar comparison cards for each skin attribute."""
    if not evaluations:
        return

    prev_label = "Previous Scan" if total_in_range == 2 else "Earlier Scan"
    e_id = int(earliest["analysis_id"])
    l_id = int(latest["analysis_id"])

    cards_html: list[str] = []
    for ev in evaluations:
        status = ev["status"]
        if status == "Improving":
            badge_cls = "pt-status-improving"
            latest_bar_color = "#5E8068"
            badge_icon = "&#10003;"
        elif status == "Needs Attention":
            badge_cls = "pt-status-attention"
            latest_bar_color = "#A95E55"
            badge_icon = "!"
        else:
            badge_cls = "pt-status-stable"
            latest_bar_color = "#B69B6D"
            badge_icon = "&bull;"

        expl_html = (
            f'<div class="pt-attr-expl">{html.escape(ev["explanation"])}</div>'
            if ev["explanation"]
            else ""
        )

        cards_html.append(
            f'<div class="pt-attr-card">'
            f'<div class="pt-attr-head">'
            f'<div>'
            f'<div class="pt-attr-name">{html.escape(ev["label"])}</div>'
            f'{expl_html}'
            f'</div>'
            f'<span class="pt-status-badge {badge_cls}"><span>{badge_icon}</span> {html.escape(status)}</span>'
            f'</div>'
            f'<div class="pt-bars-stack">'
            f'<div>'
            f'<div class="pt-bar-meta">'
            f'<span class="pt-bar-lbl">{prev_label} (#{e_id})</span>'
            f'<span class="pt-bar-val" style="color:#65534B;">{ev["prev_pct"]}%</span>'
            f'</div>'
            f'<div class="pt-bar-track">'
            f'<div class="pt-bar-fill" style="width:{ev["prev_pct"]}%;background:#C9B9A6;"></div>'
            f'</div>'
            f'</div>'
            f'<div>'
            f'<div class="pt-bar-meta">'
            f'<span class="pt-bar-lbl-strong">Latest Scan (#{l_id})</span>'
            f'<span class="pt-bar-val">{ev["latest_pct"]}%</span>'
            f'</div>'
            f'<div class="pt-bar-track">'
            f'<div class="pt-bar-fill" style="width:{ev["latest_pct"]}%;background:{latest_bar_color};"></div>'
            f'</div>'
            f'</div>'
            f'</div>'
            f'<div class="pt-attr-foot">{html.escape(ev["summary"])}</div>'
            f'</div>'
        )

    st.html(
        f'<div class="pt-section-head">'
        f'<div class="pt-section-title">Skin Attribute Progress</div>'
        f'<div class="pt-section-sub">Each skin area compared directly between Scan #{e_id} and Scan #{l_id} — no confusing graphs.</div>'
        f'</div>'
        f'<div class="pt-attr-grid">{"".join(cards_html)}</div>'
    )


def _render_scan_history_timeline(
    filtered: list[dict[str, Any]],
    total_all_scans: int,
    hist_map: dict[int, dict[str, Any]],
) -> None:
    """Render a clean, modern Scan History Timeline preserving all records and detail access."""
    subtitle = f"Showing {len(filtered)} recorded scan{'s' if len(filtered) != 1 else ''}"
    if len(filtered) < total_all_scans:
        subtitle += f" in selected dates ({total_all_scans} total)"
    subtitle += " — newest first."

    st.html(
        f'<div class="pt-section-head">'
        f'<div class="pt-section-title">Scan History Timeline</div>'
        f'<div class="pt-section-sub">{html.escape(subtitle)}</div>'
        f'</div>'
    )

    n = len(filtered)
    for idx in range(n - 1, -1, -1):
        curr = filtered[idx]
        prev = filtered[idx - 1] if idx > 0 else None
        scan_id = int(curr["analysis_id"])
        hist_item = hist_map.get(scan_id) or {}
        date_str = _format_scan_date(hist_item.get("created_at") or curr.get("recorded_at") or "")
        detected_count = int(curr.get("detected_count", 0))
        storage_txt = "Photo saved" if hist_item.get("image_stored") else "Scores only"

        if idx == n - 1:
            role_badge = '<span class="derma-pill-sage">Latest Scan</span>'
        elif idx == 0:
            role_badge = '<span class="derma-pill-tag">Starting Scan</span>'
        else:
            role_badge = '<span class="derma-pill-tag">Check-in</span>'

        changes_pills: list[str] = []
        if prev is not None:
            step_evals = _compute_evaluations(prev, curr)
            notable = sorted(
                [ev for ev in step_evals if ev["status"] != "Stable"],
                key=lambda ev: ev["abs_diff"],
                reverse=True,
            )
            for ev in notable[:3]:
                sign = "+" if ev["diff_pts"] > 0 else ""
                pill_cls = "derma-pill-sage" if ev["status"] == "Improving" else "derma-pill-accent"
                changes_pills.append(
                    f'<span class="{pill_cls}">{html.escape(ev["label"])} '
                    f'({sign}{int(round(ev["diff_pts"]))} pts · {html.escape(ev["status"])})</span>'
                )
            if not changes_pills:
                changes_pills.append(
                    f'<span class="derma-pill-tag">Steady vs Scan #{int(prev["analysis_id"])}</span>'
                )
        else:
            changes_pills.append('<span class="derma-pill-tag">Baseline reference snapshot</span>')

        detected_concerns = [
            format_attribute_name(c)
            for c in (hist_item.get("detected_concerns") or [])
            if c != "textures_flat"
        ]
        focus_note = (
            f"Focus areas: {', '.join(detected_concerns)}"
            if detected_concerns
            else "All surface concerns within balanced range"
        )

        with st.container(border=True):
            col_info, col_action = st.columns([3.6, 1.15], vertical_alignment="center")
            with col_info:
                st.html(
                    f'<div class="pt-timeline-card-head">'
                    f'<div class="pt-timeline-title-wrap">'
                    f'<span class="pt-timeline-scan">Scan #{scan_id}</span>'
                    f'{role_badge}'
                    f'</div>'
                    f'<span class="pt-timeline-date">{html.escape(date_str)}</span>'
                    f'</div>'
                    f'<div style="font-size:0.83rem;color:#65534B;margin-bottom:0.35rem;">'
                    f'{detected_count} focus area{"s" if detected_count != 1 else ""} · {storage_txt} · {html.escape(focus_note)}'
                    f'</div>'
                    f'<div class="pt-timeline-changes">{"".join(changes_pills)}</div>'
                )
            with col_action:
                if st.button("View Full Report", key=f"pt_open_report_{scan_id}", use_container_width=True):
                    st.session_state["selected_analysis_id"] = scan_id
                    _switch_to("analysis_results")

            with st.expander(f"See Scan #{scan_id} Attribute Breakdown"):
                summary_raw = hist_item.get("summary_text") or ""
                if summary_raw:
                    st.caption(clean_user_facing_text(summary_raw))
                metrics = curr.get("metrics") or {}
                if metrics:
                    rows_html = []
                    for k, v in metrics.items():
                        pct = int(round(max(0.0, min(1.0, float(v))) * 100))
                        bar_color = "#5E8068" if k.strip().lower() in _POSITIVE_ATTRIBUTES else "#B69B6D"
                        rows_html.append(
                            f'<div style="margin-bottom:0.45rem;">'
                            f'<div class="pt-bar-meta" style="margin-bottom:0.18rem;">'
                            f'<span class="pt-bar-lbl">{html.escape(format_attribute_name(k))}</span>'
                            f'<span class="pt-bar-val">{pct}%</span>'
                            f'</div>'
                            f'<div class="pt-bar-track" style="height:7px;">'
                            f'<div class="pt-bar-fill" style="width:{pct}%;background:{bar_color};"></div>'
                            f'</div></div>'
                        )
                    st.html("".join(rows_html))


def render_progress_tracker_page() -> None:
    """Visualize historical skin attribute progress in a clear, skincare-friendly dashboard."""
    render_falling_welcome_banner(
        eyebrow="Skin Studio",
        title="Progress Tracker",
        subtitle="See how your skin is changing over time in clear, everyday skincare terms.",
        image_uri=get_image_data_uri("banners/banner_progress_tracker.jpg"),
        key="derma_banner_progress_tracker",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Progress Tracker"):
        return

    _inject_progress_tracker_css()

    client = get_api_client()
    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_skeleton_progress_tracker()

    try:
        timeline = client.get_progress_timeline()
        history = client.get_analysis_history()
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return

    skeleton_slot.empty()

    items = sorted(
        timeline.get("items", []),
        key=lambda it: (str(it.get("recorded_at", "")), int(it.get("analysis_id", 0))),
    )
    hist_items = history.get("items", [])
    hist_map = {int(it["id"]): it for it in hist_items}

    if not items:
        st.html(
            '<div class="derma-notice-card">'
            '<strong>No skin scans recorded yet</strong><br/>'
            'Complete your first scan in the Skin Analysis studio to set your baseline snapshot.'
            '</div>'
        )
        if st.button("Run First Skin Scan", type="primary"):
            _switch_to("skin_analysis")
        return

    # Guardrail: Never display misleading progress comparisons with only one scan.
    if len(items) == 1:
        baseline = items[0]
        b_id = int(baseline["analysis_id"])
        st.html(
            f'<div class="derma-notice-card">'
            f'<strong>Baseline Recorded (Scan #{b_id} · {html.escape(_format_short_date(baseline.get("recorded_at", "")))})</strong><br/>'
            f'You currently have one saved scan. Progress comparisons and personalized skin insights unlock automatically once '
            f'you record a second scan so changes are never overstated from a single snapshot.'
            f'</div>'
        )
        metrics = baseline.get("metrics") or {}
        if metrics:
            cards_html = []
            for k, v in metrics.items():
                pct = int(round(max(0.0, min(1.0, float(v))) * 100))
                bar_color = "#5E8068" if k.strip().lower() in _POSITIVE_ATTRIBUTES else "#B69B6D"
                cards_html.append(
                    f'<div class="pt-attr-card">'
                    f'<div class="pt-attr-head">'
                    f'<div class="pt-attr-name">{html.escape(format_attribute_name(k))}</div>'
                    f'<span class="pt-status-badge pt-status-stable">Baseline</span>'
                    f'</div>'
                    f'<div class="pt-bars-stack">'
                    f'<div class="pt-bar-meta"><span class="pt-bar-lbl-strong">Initial Reading</span><span class="pt-bar-val">{pct}%</span></div>'
                    f'<div class="pt-bar-track"><div class="pt-bar-fill" style="width:{pct}%;background:{bar_color};"></div></div>'
                    f'</div>'
                    f'</div>'
                )
            st.html(f'<div class="pt-attr-grid">{"".join(cards_html)}</div>')
        if st.button("Upload Next Scan to Track Progress", type="primary"):
            _switch_to("skin_analysis")
        return

    # --- 2+ Scans: Clean Skincare Progress Dashboard ---
    dates = [pd.to_datetime(it["recorded_at"]).date() for it in items]
    min_d, max_d = min(dates), max(dates)

    f1, f2, f3 = st.columns([1, 1, 2], vertical_alignment="bottom")
    with f1:
        start_date: date = st.date_input("From date", value=min_d, min_value=min_d, max_value=max_d)
    with f2:
        end_date: date = st.date_input("To date", value=max_d, min_value=min_d, max_value=max_d)
    with f3:
        st.caption(
            "Tip: Natural daylight, camera angle, and skincare residue can gently influence visual readings between scans."
        )

    filtered = [it for it, d in zip(items, dates) if start_date <= d <= end_date]

    if len(filtered) < 2:
        st.info("Select a date range containing at least two scans to view progress comparisons.")
        return

    earliest = filtered[0]
    latest = filtered[-1]
    evaluations = _compute_evaluations(earliest, latest)

    _render_progress_overview(filtered, evaluations)
    _render_skin_insights(filtered, evaluations)
    _render_before_after_cards(earliest, latest, hist_map)
    _render_attribute_progress_cards(earliest, latest, evaluations, len(filtered))
    _render_scan_history_timeline(filtered, len(items), hist_map)
