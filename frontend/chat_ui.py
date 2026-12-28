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

_DERMA_AVATAR_SVG = (
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<path d="M12 3C12 3 17.5 9.4 17.5 13.8C17.5 16.9 15.0 19.5 12 19.5C9.0 19.5 6.5 16.9 6.5 13.8C6.5 9.4 12 3 12 3Z" '
    'stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="12" cy="14" r="1.5" fill="#D6B75C"/>'
    '</svg>'
)

_CHAT_UI_CSS = """<style>
/* Hide marker container cleanly */
[data-testid="stElementContainer"]:has(.derma-chat-ui-marker) {
    display: none !important;
    margin: 0 !important;
    padding: 0 !important;
}

/* Comfortable centered ChatGPT-style conversation column (scoped strictly to AI Chatbot page) */
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"] {
    position: relative !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    margin: 0 auto 0.95rem auto !important;
    max-width: 920px !important;
    width: 100% !important;
    display: flex !important;
    align-items: flex-start !important;
    gap: 0 !important;
    box-sizing: border-box !important;
    overflow: visible !important;
}

/* Hide Streamlit's default icon box so only our circular brand/user avatar renders */
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"] [data-testid^="stChatMessageAvatar"],
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"] > div:first-child:not([data-testid="stChatMessageContent"]) {
    display: none !important;
}

.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {
    position: relative !important;
    margin: 0 !important;
    padding: 0 !important;
    max-width: 100% !important;
    min-width: 0 !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    box-sizing: border-box !important;
}

/* Allow avatar to anchor relative to the bubble while keeping sender label height natural */
.stApp:has(.derma-chat-ui-marker) [data-testid="stElementContainer"]:has(.derma-msg-role-anchor) {
    position: static !important;
    margin: 0 !important;
    padding: 0 !important;
    overflow: visible !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessageContent"] [data-testid="stVerticalBlock"] {
    gap: 0.42rem !important;
}

/* === USER MESSAGE (RIGHT-ALIGNED, COMPACT PURE-FLEXBOX BLUSH BUBBLE + USER AVATAR) === */
.derma-user-row {
    display: flex;
    flex-direction: row;
    align-items: flex-start;
    justify-content: flex-end;
    gap: 12px;
    width: 100%;
    max-width: 920px;
    margin: 0 auto 0.25rem auto;
    padding: 0;
    box-sizing: border-box;
    animation: dermaChatMsgIn 0.28s cubic-bezier(0.22, 1, 0.36, 1) both;
}
.derma-user-bubble {
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    justify-content: flex-start;
    gap: 3px;
    width: fit-content;
    max-width: min(76%, 640px);
    height: auto;
    min-height: 0;
    padding: 0.62rem 0.98rem 0.68rem 0.98rem;
    margin: 0;
    background: linear-gradient(145deg, #FDF1F0 0%, #F7E5E5 100%);
    border: 1px solid #EBD4D1;
    border-radius: 20px 6px 20px 20px;
    box-shadow: 0 4px 14px rgba(184, 76, 76, 0.065);
    box-sizing: border-box;
}
.derma-user-sender {
    font-size: 0.66rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #9E5A58;
    line-height: 1.15;
    text-align: right;
    margin: 0;
    padding: 0;
}
.derma-user-text {
    color: #1E1412;
    font-size: 0.94rem;
    line-height: 1.5;
    margin: 0;
    padding: 0;
    white-space: pre-wrap;
    overflow-wrap: break-word;
    word-break: break-word;
    text-align: left;
    max-width: 100%;
}
.derma-user-avatar {
    width: 36px;
    height: 36px;
    border-radius: 999px;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
    flex-shrink: 0;
    margin-top: 2px;
    background: linear-gradient(135deg, #B84C4C 0%, #662517 100%);
    color: #FFFFFF;
    font-size: 0.78rem;
    font-weight: 700;
    letter-spacing: 0.03em;
    box-shadow: 0 4px 12px rgba(102, 37, 23, 0.16);
    border: 2px solid #FFFFFF;
    box-sizing: border-box;
}
.derma-user-avatar img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

/* === AI ASSISTANT MESSAGE (LEFT-ALIGNED, IVORY CONTAINER + DERMAAI AVATAR) === */
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) {
    justify-content: flex-start !important;
    padding-left: 48px !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] {
    width: fit-content !important;
    max-width: min(86%, 760px) !important;
    background: rgba(255, 252, 250, 0.96) !important;
    border: 1px solid #EADDD6 !important;
    border-radius: 6px 20px 20px 20px !important;
    padding: 0.88rem 1.15rem !important;
    box-shadow: 0 6px 20px rgba(102, 37, 23, 0.045) !important;
    color: #1E1715 !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] p,
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] li {
    color: #241C19 !important;
    font-size: 0.94rem !important;
    line-height: 1.64 !important;
    overflow-wrap: break-word !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] h1,
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] h2,
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] h3,
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] h4 {
    font-family: 'Cormorant Garamond', Georgia, serif !important;
    color: #150604 !important;
    margin: 0.45rem 0 0.25rem 0 !important;
    line-height: 1.2 !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] ul,
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] ol {
    padding-left: 1.2rem !important;
    margin: 0.25rem 0 !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] strong {
    color: #150604 !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] a {
    color: #B84C4C !important;
    text-decoration: underline;
    text-underline-offset: 2px;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] code {
    background: #F6EFE9 !important;
    color: #662517 !important;
    padding: 0.1rem 0.35rem !important;
    border-radius: 6px !important;
    font-size: 0.85em !important;
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] hr {
    border: none !important;
    border-top: 1px solid #EADDD6 !important;
    margin: 0.65rem 0 !important;
}

/* Circular Avatars pinned cleanly outside each bubble */
.derma-msg-avatar {
    position: absolute !important;
    top: 2px !important;
    width: 36px !important;
    height: 36px !important;
    border-radius: 999px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    overflow: hidden !important;
    flex-shrink: 0 !important;
    box-shadow: 0 4px 12px rgba(102, 37, 23, 0.16) !important;
    border: 2px solid #FFFFFF !important;
    box-sizing: border-box !important;
    pointer-events: none !important;
}
.derma-msg-avatar--ai {
    left: -48px !important;
    background: linear-gradient(135deg, #B84C4C 0%, #9E3E3E 100%) !important;
}

/* Sender micro-label inside bubble for editorial clarity */
.derma-msg-sender {
    font-size: 0.66rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 0.22rem;
    line-height: 1;
}
.derma-msg-sender--ai {
    color: #5E8068;
}

/* ChatGPT-style smooth entrance for messages */
@keyframes dermaChatMsgIn {
    0% { opacity: 0; transform: translateY(8px); }
    100% { opacity: 1; transform: translateY(0); }
}
.stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"] {
    animation: dermaChatMsgIn 0.28s cubic-bezier(0.22, 1, 0.36, 1) both;
}

/* ChatGPT-style circular rotating AI Thinking Indicator */
@keyframes dermaChatSpin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}
@keyframes dermaChatPulse {
    0%, 100% { opacity: 0.52; transform: scale(0.92); }
    50% { opacity: 1; transform: scale(1.08); }
}
@keyframes dermaDotBounce {
    0%, 80%, 100% { opacity: 0.32; transform: translateY(0); }
    40% { opacity: 1; transform: translateY(-2.5px); }
}
.derma-ai-thinking {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    padding: 0.18rem 0.1rem;
    min-height: 28px;
}
.derma-ai-spinner {
    width: 18px;
    height: 18px;
    border-radius: 999px;
    border: 2.2px solid #F1D9D6;
    border-top-color: #B84C4C;
    border-right-color: #D49A93;
    animation: dermaChatSpin 0.85s linear infinite;
    flex-shrink: 0;
}
.derma-ai-thinking-label {
    font-size: 0.88rem;
    font-weight: 500;
    color: #7A5854;
    letter-spacing: 0.01em;
    animation: dermaChatPulse 1.8s ease-in-out infinite;
}
.derma-ai-thinking-dots {
    display: inline-flex;
    align-items: center;
    gap: 3px;
    margin-left: -4px;
}
.derma-ai-thinking-dots span {
    width: 4px;
    height: 4px;
    border-radius: 999px;
    background: #B84C4C;
    display: inline-block;
    animation: dermaDotBounce 1.25s ease-in-out infinite;
}
.derma-ai-thinking-dots span:nth-child(2) { animation-delay: 0.16s; }
.derma-ai-thinking-dots span:nth-child(3) { animation-delay: 0.32s; }

/* Extra bottom clearance so the fixed chat input never covers the latest message */
.stApp:has(.derma-chat-ui-marker) .block-container {
    padding-bottom: 6.5rem !important;
}

/* Keep welcome card & toolbar aligned cleanly with the 920px conversation column */
.derma-chat-shell-max {
    max-width: 920px;
    margin: 0 auto;
    width: 100%;
    box-sizing: border-box;
}

/* Welcome card responsive grid (matches existing desktop styling) */
.derma-chat-welcome-card {
    background: rgba(255, 252, 250, 0.96);
    border: 1px solid #EADDD6;
    border-radius: 22px;
    padding: 1.6rem 1.8rem;
    display: grid;
    grid-template-columns: 1.35fr 0.85fr;
    gap: 1.25rem;
    align-items: center;
    margin: 0.35rem 0 0.65rem 0;
    box-sizing: border-box;
    box-shadow: 0 6px 22px rgba(102, 37, 23, 0.045);
}
.derma-chat-welcome-media {
    border-radius: 16px;
    overflow: hidden;
    height: 170px;
}
.derma-chat-welcome-media img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

@media (max-width: 720px) {
    .derma-chat-welcome-card {
        grid-template-columns: 1fr;
        padding: 1.15rem 1.05rem;
        gap: 0.9rem;
        border-radius: 18px;
    }
    .derma-chat-welcome-media {
        height: 155px;
    }
    .derma-user-row {
        gap: 9px;
    }
    .derma-user-bubble {
        max-width: 84%;
        padding: 0.58rem 0.86rem 0.62rem 0.86rem;
    }
    .derma-user-avatar {
        width: 32px;
        height: 32px;
        font-size: 0.72rem;
    }
    .stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) {
        padding-left: 42px !important;
    }
    .stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] {
        max-width: 94% !important;
        padding: 0.74rem 0.95rem !important;
    }
    .derma-msg-avatar {
        width: 32px !important;
        height: 32px !important;
    }
    .derma-msg-avatar--ai {
        left: -42px !important;
    }
}
@media (max-width: 480px) {
    .stApp:has(.derma-chat-ui-marker) .block-container {
        padding-bottom: 7rem !important;
    }
    .derma-user-bubble {
        max-width: 86%;
        padding: 0.52rem 0.78rem 0.58rem 0.78rem;
    }
    .derma-user-text,
    .stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] p,
    .stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"]:has(.derma-msg-ai) [data-testid="stChatMessageContent"] li {
        font-size: 0.9rem !important;
    }
    .stApp:has(.derma-chat-ui-marker) [data-testid="stChatInput"] {
        max-width: calc(100vw - 1.2rem) !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }
}

@media (prefers-reduced-motion: reduce) {
    .stApp:has(.derma-chat-ui-marker) [data-testid="stChatMessage"],
    .derma-user-row,
    .derma-ai-spinner,
    .derma-ai-thinking-label,
    .derma-ai-thinking-dots span {
        animation: none !important;
    }
}
</style>"""


def _user_avatar_content() -> tuple[str, str]:
    """Return `(initials_or_img_html, display_name)` from the authenticated user profile."""
    user = st.session_state.get("auth_user") or {}
    raw_name = str(user.get("full_name") or user.get("username") or "You").strip()
    parts = [p for p in raw_name.split() if p]
    if len(parts) >= 2:
        initials = (parts[0][0] + parts[1][0]).upper()
    elif parts:
        initials = parts[0][:2].upper()
    else:
        initials = "ME"

    img_url = str(
        user.get("avatar_url") or user.get("profile_image") or user.get("photo_url") or ""
    ).strip()
    if img_url and img_url.startswith(("http://", "https://", "data:image/")):
        safe_url = html.escape(img_url, quote=True)
        safe_alt = html.escape(raw_name, quote=True)
        return f'<img src="{safe_url}" alt="{safe_alt}" />', raw_name

    return html.escape(initials), raw_name


def _render_user_message(message_text: str) -> None:
    """Render a compact, right-aligned user bubble with top-right username and aligned circular avatar."""
    avatar_inner, display_name = _user_avatar_content()
    first_name = html.escape(display_name.split()[0] if display_name.split() else "You")
    safe_msg = html.escape(str(message_text or ""))
    st.html(
        f'<div class="derma-user-row">'
        f'<div class="derma-user-bubble">'
        f'<div class="derma-user-sender">{first_name}</div>'
        f'<div class="derma-user-text">{safe_msg}</div>'
        f'</div>'
        f'<div class="derma-user-avatar" aria-hidden="true">{avatar_inner}</div>'
        f'</div>'
    )


def _render_ai_message_header() -> None:
    """Inject role anchor, circular DermaAI avatar, and assistant label inside an AI bubble."""
    st.html(
        f'<span class="derma-msg-role-anchor derma-msg-ai" style="display:none;" aria-hidden="true"></span>'
        f'<div class="derma-msg-avatar derma-msg-avatar--ai" aria-hidden="true">{_DERMA_AVATAR_SVG}</div>'
        f'<div class="derma-msg-sender derma-msg-sender--ai">dermaAI</div>'
    )


def _render_ai_thinking_indicator() -> None:
    """Render a ChatGPT-style rotating circular thinking indicator while waiting for the reply."""
    st.html(
        '<div class="derma-ai-thinking" role="status" aria-live="polite">'
        '<span class="derma-ai-spinner" aria-hidden="true"></span>'
        '<span class="derma-ai-thinking-label">Thinking</span>'
        '<span class="derma-ai-thinking-dots" aria-hidden="true"><span></span><span></span><span></span></span>'
        '</div>'
    )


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
        st.warning("Your DermaAI login session expired. Please sign in again from the profile menu.")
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
        f'<div class="derma-chat-shell-max">'
        f'<div class="derma-chat-welcome-card">'
        f'<div>'
        f'<span class="nue-gold-pill">Beauty Concierge</span>'
        f'<h2 style="font-family:\'Cormorant Garamond\',Georgia,serif;font-size:2rem;font-weight:700;color:#150604;margin:0.15rem 0 0.4rem 0;line-height:1.12;">'
        f'Ask anything about your <em style="color:#B84C4C;">skin ritual</em></h2>'
        f'<p style="font-size:0.9rem;color:#6C5850;line-height:1.5;margin:0;">{html.escape(subtitle)}</p>'
        f'</div>'
        f'<div class="derma-chat-welcome-media">'
        f'<img src="{hero_uri}" alt="Skincare editorial portrait" />'
        f'</div></div></div>'
    )


def render_chatbot_page(api_base_url: str) -> None:
    """Render the interactive DermaAI Skincare Concierge chat interface."""
    st.markdown(_CHAT_UI_CSS, unsafe_allow_html=True)
    st.html('<span class="derma-chat-ui-marker" style="display:none;" aria-hidden="true"></span>')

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
        if role == "user":
            _render_user_message(msg.get("message", ""))
        else:
            with st.chat_message("assistant"):
                _render_ai_message_header()
                st.markdown(msg.get("message", ""))

    user_input = st.chat_input(
        "Ask about your skin analysis, routine, or ingredients..."
    )
    render_electric_chat_border()
    prompt_to_send = queued_prompt or user_input

    if prompt_to_send:
        st.session_state["chat_messages"].append({"role": "user", "message": prompt_to_send})
        _render_user_message(prompt_to_send)

        with st.chat_message("assistant"):
            _render_ai_message_header()
            reply_slot = st.empty()
            with reply_slot.container():
                _render_ai_thinking_indicator()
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
