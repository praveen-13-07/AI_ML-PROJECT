"""Page 8: DermaAI Assistant Conversational Skincare Chatbot."""

import streamlit as st

from frontend.chat_ui import render_chatbot_page
from frontend.components import get_image_data_uri, render_auth_gate, render_cosmetic_disclaimer
from frontend.falling_text import render_falling_welcome_banner


def render_ai_chatbot_page() -> None:
    """Render the integrated DermaAI Skincare Concierge chat interface."""
    render_falling_welcome_banner(
        eyebrow="Beauty Concierge",
        title="AI Skincare Concierge",
        subtitle="Personal guidance on skin attributes, gentle active pairings, and daily AM/PM rituals.",
        image_uri=get_image_data_uri("banners/banner_ai_chatbot.jpg"),
        key="derma_banner_ai_chatbot",
    )
    render_cosmetic_disclaimer()
    if not render_auth_gate("AI Chatbot"):
        return
    base_url = st.session_state.get("api_base_url", "http://127.0.0.1:8000")
    render_chatbot_page(base_url)
