"""Reusable Streamlit UI component for DermaAI Assistant.

Uses `frontend.api_client.DermaAPIClient` to communicate strictly with the
FastAPI backend over HTTP. Never imports backend secrets or SQLite directly.
"""

import html

import streamlit as st

from frontend.api_client import APIError, DermaAPIClient
from frontend.components import (
    clear_auth_session,
    get_image_data_uri,
    handle_api_error,
    render_skeleton_chat_reply,
)
from frontend.electric_border import render_electric_chat_border


DEFAULT_SUGGESTIONS = [
    "Explain my latest skin analysis.",
    "What is niacinamide used for?",
    "Explain my AM skincare routine.",
    "Which ingredients should I avoid?",
    "Can I use vitamin C and niacinamide together?",
    "Explain my recommended products.",
]


def _render_llm_config_notice(
    status_info: dict | None, status_error: APIError | None = None
) -> None:
    """Display non-secret backend LLM configuration status or setup guidance."""
    if status_error is not None:
        st.warning(
            f"Unable to verify assistant availability right now: {status_error.message}"
        )
        return

    if not status_info:
        st.warning("Assistant configuration status is currently unavailable.")
        return

    if not status_info.get("configured"):
        msg = html.escape(
            str(status_info.get("message") or "Assistant service is not configured yet.")
        )
        st.markdown(
            f'<div class="derma-notice-card"><strong>Chatbot API Configuration Required</strong><br/>{msg}</div>',
            unsafe_allow_html=True,
        )
        return

    if status_info.get("runtime_ok") is False:
        err_type = str(status_info.get("error_type") or "provider_error")
        err_msg = html.escape(
            str(status_info.get("error_message") or "The assistant service reported an error.")
        )
        if err_type == "auth_error":
            title = "Invalid LLM API Credentials"
        elif err_type == "quota_error":
            title = "Assistant Quota Limit Reached"
        elif err_type == "rate_limit":
            title = "Assistant Rate Limit Reached"
        elif err_type == "unsupported_model":
            title = "Unsupported Assistant Model Configured"
        elif err_type in {"network_error", "timeout", "provider_error"}:
            title = "Assistant Network or Service Issue"
        else:
            title = "Assistant Service Error"
        st.markdown(
            f'<div class="derma-notice-card"><strong>{title}</strong><br/>{err_msg}</div>',
            unsafe_allow_html=True,
        )
        return

    st.caption(
        f"LLM Provider Ready: `{status_info.get('provider')}` · Model: `{status_info.get('model')}`"
    )


def _render_chat_send_error(exc: APIError) -> None:
    """Render clear, actionable chatbot error messages without leaking secrets or logging out."""
    msg_lower = exc.message.lower()
    if exc.is_auth_expired:
        clear_auth_session()
        st.warning("Your DermaAI login session expired. Please sign in again from the sidebar.")
    elif exc.status_code == 503:
        st.warning(f"Assistant is not configured yet: {exc.message}")
    elif exc.status_code == 402:
        st.error(f"Assistant quota or billing limit reached: {exc.message}")
    elif exc.status_code == 429:
        st.warning(f"Assistant rate limit reached: {exc.message}")
    elif exc.status_code == 504:
        st.warning(f"Assistant request timed out: {exc.message}")
    elif exc.status_code == 400:
        st.error(f"Request error: {exc.message}")
    elif exc.status_code == 502:
        if "authentication failed" in msg_lower or "api key" in msg_lower:
            st.error(f"Invalid assistant API credentials: {exc.message}")
        elif "network error" in msg_lower:
            st.error(f"Network error contacting assistant service: {exc.message}")
        else:
            st.error(f"Assistant service temporarily unavailable: {exc.message}")
    elif exc.status_code == 0:
        st.error(exc.message)
    else:
        st.error(f"Unable to send message: {exc.message}")


def _render_beauty_chat_welcome(subtitle: str) -> None:
    """Render a luxury beauty-editorial welcome card for empty chat sessions."""
    hero_uri = get_image_data_uri("editorial_cream_model.jpg")
    st.html(
        f'<div style="background:#FFFFFF;border:1px solid #E5D9C8;border-radius:22px;padding:1.6rem 1.8rem;display:grid;grid-template-columns:1.35fr 0.85fr;gap:1.25rem;align-items:center;margin:0.35rem 0 0.65rem 0;box-sizing:border-box;">'
        f'<div>'
        f'<span class="nue-gold-pill">Beauty Concierge</span>'
        f'<h2 style="font-family:\'Cormorant Garamond\',Georgia,serif;font-size:2rem;font-weight:700;color:#150604;margin:0.15rem 0 0.4rem 0;line-height:1.12;">'
        f'Ask anything about your <em style="color:#B84C4C;">skin ritual</em></h2>'
        f'<p style="font-size:0.9rem;color:#6C5850;line-height:1.5;margin:0;">{html.escape(subtitle)}</p>'
        f'</div>'
        f'<div style="border-radius:16px;overflow:hidden;height:170px;">'
        f'<img src="{hero_uri}" alt="Skincare editorial portrait" style="width:100%;height:100%;object-fit:cover;display:block;" />'
        f'</div></div>'
    )


def render_chatbot_page(api_base_url: str) -> None:
    """Render the interactive DermaAI Skincare Concierge chat interface."""
    token = st.session_state.get("auth_token")
    if not token:
        _render_beauty_chat_welcome(
            "Sign in to consult with DermaAI about your skin scans, active ingredients, and AM/PM routines."
        )
        return

    client = DermaAPIClient(base_url=api_base_url, token=token)

    llm_status = None
    status_error: APIError | None = None
    try:
        llm_status = client.get_chat_status()
    except APIError as exc:
        status_error = exc

    try:
        suggestions = client.get_chat_suggestions().get("suggestions", DEFAULT_SUGGESTIONS)
    except APIError:
        suggestions = list(DEFAULT_SUGGESTIONS)

    has_issue = (
        status_error is not None
        or not llm_status
        or not llm_status.get("configured")
        or llm_status.get("runtime_ok") is False
    )
    if has_issue:
        _render_llm_config_notice(llm_status, status_error=status_error)

    if "chat_messages" not in st.session_state:
        try:
            hist = client.get_chat_history()
            st.session_state["chat_messages"] = hist.get("items", [])
        except APIError as exc:
            handle_api_error(exc)
            st.session_state["chat_messages"] = []

    messages = st.session_state.get("chat_messages", [])

    bar_spacer, bar_new, bar_clear = st.columns([4.2, 1, 1.1])
    with bar_new:
        if st.button("New Chat", key="chat_new_btn", use_container_width=True):
            st.session_state["chat_messages"] = []
            st.rerun()
    with bar_clear:
        if st.button("Clear History", key="chat_clear_btn", use_container_width=True):
            try:
                res = client.clear_chat_history()
                st.session_state["chat_messages"] = []
                st.success(res.get("message", "Chat history cleared."))
                st.rerun()
            except APIError as exc:
                handle_api_error(exc)

    queued_prompt: str | None = None
    if not messages:
        _render_beauty_chat_welcome(
            "Ask about your latest skin analysis, ingredient pairings, or personalized AM/PM skincare steps."
        )
        s_cols = st.columns(2)
        for idx, suggestion in enumerate(suggestions[:4]):
            with s_cols[idx % 2]:
                if st.button(suggestion, key=f"suggest_btn_{idx}", use_container_width=True):
                    queued_prompt = suggestion

    for msg in messages:
        role = "assistant" if msg.get("role") == "assistant" else "user"
        with st.chat_message(role):
            st.markdown(msg.get("message", ""))

    user_input = st.chat_input(
        "Ask about your skin analysis, routine, or ingredients..."
    )
    render_electric_chat_border()
    prompt_to_send = queued_prompt or user_input

    if prompt_to_send:
        st.session_state["chat_messages"].append({"role": "user", "message": prompt_to_send})
        with st.chat_message("user"):
            st.markdown(prompt_to_send)

        with st.chat_message("assistant"):
            reply_slot = st.empty()
            with reply_slot.container():
                render_skeleton_chat_reply()
            try:
                result = client.send_chat(
                    message=prompt_to_send,
                    analysis_id=st.session_state.get("selected_analysis_id"),
                )
                reply_text = result["reply"]
                reply_slot.markdown(reply_text)
                st.session_state["chat_messages"].append(
                    {"role": "assistant", "message": reply_text}
                )
            except APIError as exc:
                reply_slot.empty()
                st.session_state["chat_messages"].pop()
                _render_chat_send_error(exc)
