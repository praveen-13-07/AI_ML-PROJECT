"""Page 2: Skin Image Upload & Skin Attribute Inference."""

import base64
from io import BytesIO
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    ATTRIBUTE_LABELS,
    format_analysis_summary,
    format_attribute_name,
    get_api_client,
    get_image_data_uri,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_interactive_facial_scanner,
    render_scin_bar_chart,
    render_skeleton_analysis_report,
)
from frontend.falling_text import render_falling_welcome_banner


def _detect_face_box_normalized(raw_bytes: bytes) -> tuple[float, float, float, float] | None:
    """Detect the primary facial bounding box normalized to [0, 1] image coordinates."""
    try:
        arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if bgr is None or bgr.size == 0:
            return None
        img_h, img_w = bgr.shape[:2]
        if img_w <= 0 or img_h <= 0:
            return None
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        cascade = cv2.CascadeClassifier(str(cascade_path))
        if cascade.empty():
            return None
        faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(48, 48))
        if len(faces) == 0:
            return None
        x, y, w, h = max(faces, key=lambda rect: int(rect[2]) * int(rect[3]))
        return (
            round(float(x) / img_w, 4),
            round(float(y) / img_h, 4),
            round(float(w) / img_w, 4),
            round(float(h) / img_h, 4),
        )
    except Exception:
        return None


def _encode_session_thumbnail(raw_bytes: bytes, max_width: int = 520) -> str:
    """Create a lightweight JPEG data URI for in-session facial report previews."""
    try:
        with Image.open(BytesIO(raw_bytes)) as img:
            rgb = img.convert("RGB")
            if rgb.width > max_width:
                h = int(rgb.height * (max_width / rgb.width))
                rgb = rgb.resize((max_width, h), Image.Resampling.LANCZOS)
            buf = BytesIO()
            rgb.save(buf, format="JPEG", quality=85, optimize=True)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/jpeg;base64,{b64}"
    except Exception:
        return ""


def render_skin_analysis_page() -> None:
    """Allow authenticated users to upload a facial image and run skin attribute analysis."""
    render_falling_welcome_banner(
        eyebrow="Skin Studio",
        title="Facial Skin Analysis",
        subtitle="Evaluate five observable surface texture and tone attributes from natural daylight photography.",
        image_uri=get_image_data_uri("banners/banner_skin_analysis.jpg"),
        key="derma_banner_skin_analysis",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Skin Analysis"):
        return

    client = get_api_client()

    col_guide, col_upload = st.columns([1, 1.35], gap="medium", vertical_alignment="top")
    with col_guide:
        ref_uri = get_image_data_uri("hero_model.jpg")
        st.html(
            f'<div style="background:var(--derma-white);border:1px solid var(--derma-border);border-radius:18px;overflow:hidden;box-shadow:0 6px 20px rgba(64,48,43,0.065);">'
            f'<img src="{ref_uri}" alt="Natural daylight portrait example" style="width:100%;height:158px;object-fit:cover;object-position:center 20%;display:block;" />'
            f'<div style="padding:0.85rem 1rem;">'
            f'<div class="derma-eyebrow">Photo Guidance</div>'
            f'<div style="font-size:0.86rem;color:#65534B;line-height:1.45;">'
            f'Capture a clear, front-facing photo in soft natural daylight. Avoid heavy filters '
            f'or harsh colored lighting for reliable surface texture readings.'
            f'</div></div></div>'
        )

    with col_upload:
        with st.container(border=True):
            st.markdown("### Upload Your Photo")
            uploaded = st.file_uploader(
                "Choose a facial skin photo (JPG, JPEG, or PNG)",
                type=["jpg", "jpeg", "png"],
                accept_multiple_files=False,
            )
            consent_to_store = st.checkbox(
                "Save uploaded photo to my private analysis history (optional)",
                value=False,
            )
            allow_close_up = st.checkbox(
                "Close-up skin area (skip full-face framing check)",
                value=False,
            )

    if uploaded is not None:
        col_img, col_act = st.columns([0.85, 1.15], gap="medium", vertical_alignment="center")
        with col_img:
            with st.container(border=True):
                st.image(uploaded, caption=uploaded.name, use_container_width=True)
        with col_act:
            with st.container(border=True):
                st.markdown("### Ready to Analyze")
                storage_mode = "Saved privately" if consent_to_store else "Processed in memory only"
                st.markdown(
                    f"**File:** {uploaded.name} ({uploaded.size / 1024:.1f} KB)  \n"
                    f"**Privacy Mode:** {storage_mode}"
                )
                run_clicked = st.button("Run Skin Analysis", type="primary", use_container_width=True)

        if run_clicked:
            skeleton_slot = st.empty()
            with skeleton_slot.container():
                render_skeleton_analysis_report()
            try:
                raw_bytes = uploaded.getvalue()
                result = client.analyze_image(
                    filename=uploaded.name,
                    file_bytes=raw_bytes,
                    content_type=uploaded.type or "image/png",
                    consent_to_store_image=consent_to_store,
                    allow_close_up_skin=allow_close_up,
                )
                thumb_uri = _encode_session_thumbnail(raw_bytes)
                if thumb_uri:
                    st.session_state.setdefault("analysis_images", {})[result["id"]] = thumb_uri
                face_box = _detect_face_box_normalized(raw_bytes)
                if face_box is not None:
                    st.session_state.setdefault("analysis_face_boxes", {})[result["id"]] = face_box
                st.session_state["last_analysis"] = result
                st.session_state["selected_analysis_id"] = result["id"]
                skeleton_slot.empty()
                st.success(f"Analysis #{result['id']} completed and saved.")
            except APIError as exc:
                skeleton_slot.empty()
                handle_api_error(exc)

    last_res = st.session_state.get("last_analysis")
    if last_res:
        st.markdown(f"### Latest Analysis Result (#{last_res['id']})")
        session_imgs = st.session_state.get("analysis_images") or {}
        session_boxes = st.session_state.get("analysis_face_boxes") or {}
        col_scan, col_details = st.columns([1.0, 1.15], gap="medium", vertical_alignment="center")
        with col_scan:
            render_interactive_facial_scanner(
                predictions=last_res.get("predictions", []),
                face_image_uri=session_imgs.get(last_res["id"]),
                face_box=session_boxes.get(last_res["id"]),
                scan_id=last_res["id"],
                recorded_at=str(last_res.get("created_at", "")),
                image_stored=bool(last_res.get("image_stored", False)),
                summary_text=format_analysis_summary(last_res),
                animate_scan=True,
            )
        with col_details:
            render_scin_bar_chart(last_res.get("predictions", []), title=f"Scan #{last_res['id']} Attribute Scores")

        # Full-width summary card below the balanced scanner + Attribute Scores row
        with st.container(border=True):
            st.markdown("#### Observable Attribute Summary")
            st.write(format_analysis_summary(last_res))
            for p in last_res.get("predictions", []):
                key = p["concern_name"]
                name = format_attribute_name(key)
                if key == "textures_flat":
                    status = "Even Surface" if p["is_detected"] else "Moderate"
                else:
                    status = "Needs Attention" if p["is_detected"] else "Balanced"
                desc = ATTRIBUTE_LABELS.get(key, {}).get("explanation", "")
                st.markdown(
                    f"**{name}** — {int(round(float(p['probability']) * 100))}% ({status})  \n"
                    f"<span style='font-size:0.84rem;color:#65534B;'>{desc}</span>",
                    unsafe_allow_html=True,
                )

        c_nav1, c_nav2, c_nav3 = st.columns(3, gap="small", vertical_alignment="center")
        with c_nav1:
            if st.button("Back to Dashboard", use_container_width=True):
                ref = st.session_state.get("page_refs", {}).get("dashboard")
                if ref is not None:
                    st.switch_page(ref)
        with c_nav2:
            if st.button("Open Full Visual Report", use_container_width=True):
                ref = st.session_state.get("page_refs", {}).get("analysis_results")
                if ref is not None:
                    st.switch_page(ref)
        with c_nav3:
            if st.button("Get Personalized Recommendations", type="primary", use_container_width=True):
                ref = st.session_state.get("page_refs", {}).get("recommendations")
                if ref is not None:
                    st.switch_page(ref)
