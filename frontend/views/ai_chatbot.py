"""Page 8: DermaAI Assistant Conversational Skincare Chatbot."""

import streamlit as st

from frontend.chat_ui import render_chatbot_page
from frontend.components import render_auth_gate, render_cosmetic_disclaimer, render_page_header


def render_ai_chatbot_page() -> None:
    """Render the integrated DermaAI Skincare Concierge chat interface."""
    render_page_header(
        "Beauty Concierge",
        "AI Skincare Concierge",
        "Personal guidance on skin attributes, gentle active pairings, and daily AM/PM rituals.",
        image_filename="hero_model.jpg",
    )
    render_cosmetic_disclaimer()
    if not render_auth_gate("AI Chatbot"):
        return
    base_url = st.session_state.get("api_base_url", "http://127.0.0.1:8000")
    render_chatbot_page(base_url)
