"""DermaAI — Multi-Page Streamlit Application Entry Point with Auth-Gated Routing."""

import html
import json
import os
import sys
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from frontend.api_client import APIError, DermaAPIClient  # noqa: E402
from frontend.top_nav import LOGOUT_ACTION, render_authenticated_top_nav  # noqa: E402
from frontend.branched_menu import resolve_active_key  # noqa: E402
from frontend.components import (  # noqa: E402
    clear_auth_session,
    inject_public_layout_css,
    inject_theme_css,
    render_ambient_page_decor,
    render_brand_logo,
)
from frontend.glossy_cards import install_glossy_card_hover  # noqa: E402
from frontend.light_tunnel_bg import render_light_tunnel_background  # noqa: E402
from frontend.views.ai_chatbot import render_ai_chatbot_page  # noqa: E402
from frontend.views.analysis_results import render_analysis_results_page  # noqa: E402
from frontend.views.auth import render_login_page, render_signup_page  # noqa: E402
from frontend.views.dashboard import render_dashboard_page  # noqa: E402
from frontend.views.ingredient_explorer import render_ingredient_explorer_page  # noqa: E402
from frontend.views.landing import render_landing_page  # noqa: E402
from frontend.views.progress_tracker import render_progress_tracker_page  # noqa: E402
from frontend.views.recommendations import render_recommendations_page  # noqa: E402
from frontend.views.settings import render_settings_page  # noqa: E402
from frontend.views.skin_analysis import render_skin_analysis_page  # noqa: E402
from frontend.views.skin_profile import render_skin_profile_page  # noqa: E402
from frontend.views.skincare_routine import render_skincare_routine_page  # noqa: E402


def _resolve_api_base_url() -> str:
    """Resolve the FastAPI base URL from env vars, Streamlit secrets, or localhost fallback."""
    env_url = (os.getenv("DERMAAI_API_URL") or "").strip().rstrip("/")
    if env_url:
        return env_url

    try:
        secret_url = str(st.secrets.get("DERMAAI_API_URL", "") or "").strip().rstrip("/")
        if secret_url:
            return secret_url
    except Exception:
        pass

    return "http://127.0.0.1:8000"


def _init_session_state() -> None:
    default_api = _resolve_api_base_url()
    st.session_state.setdefault("api_base_url", default_api)
    st.session_state.setdefault("auth_token", None)
    st.session_state.setdefault("auth_user", None)
    st.session_state.setdefault("show_auth_page", False)
    st.session_state.setdefault("auth_mode", "login")
    st.session_state.setdefault("page_refs", {})
    st.session_state.setdefault("public_page_refs", {})
    st.session_state.setdefault("sidebar_collapsed", False)
    st.session_state["_multipage_router"] = True


def _user_initials(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    if parts:
        return parts[0][:2].upper()
    return "DA"


def _restore_session_from_cookie() -> None:
    """Restore authenticated state synchronously on browser refresh using the stored token cookie."""
    if st.session_state.get("auth_token") or st.session_state.get("_cookie_checked"):
        return
    pending = st.session_state.get("_pending_cookie_op")
    if isinstance(pending, tuple) and pending and pending[0] == "clear":
        return

    st.session_state["_cookie_checked"] = True
    try:
        cookie_token = str(st.context.cookies.get("dermaai_auth_token") or "").strip()
    except Exception:
        return
    if not cookie_token:
        return

    client = DermaAPIClient(base_url=st.session_state["api_base_url"], token=cookie_token)
    try:
        profile = client.get_profile()
        st.session_state["auth_token"] = cookie_token
        st.session_state["auth_user"] = profile["user"]
    except APIError:
        st.session_state["_pending_cookie_op"] = ("clear", "")


def _sync_auth_cookie() -> None:
    """Persist or clear the browser auth cookie across reloads via a zero-height script."""
    op = st.session_state.pop("_pending_cookie_op", None)
    if not op:
        return
    action, token = op
    if action == "set" and token:
        cookie_expr = f"dermaai_auth_token={token}; path=/; max-age=604800; SameSite=Lax"
    else:
        cookie_expr = "dermaai_auth_token=; path=/; max-age=0; SameSite=Lax"

    js_val = json.dumps(cookie_expr)
    components.html(
        f"<script>try{{window.parent.document.cookie={js_val};}}catch(e){{document.cookie={js_val};}}</script>",
        height=0,
        scrolling=False,
    )


def _render_sidebar_footer() -> None:
    """Render both expanded and collapsed bottom branding + profile sections controlled purely via CSS."""
    user = st.session_state.get("auth_user")
    token = st.session_state.get("auth_token")

    expanded_brand = (
        '<div class="derma-brand-wrap">'
        '<div class="derma-brand-mark" aria-hidden="true">'
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M12 3C12 3 17.5 9.4 17.5 13.8C17.5 16.9 15.0 19.5 12 19.5C9.0 19.5 6.5 16.9 6.5 13.8C6.5 9.4 12 3 12 3Z" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="12" cy="14" r="1.5" fill="#D6B75C"/>'
        '</svg>'
        '</div>'
        '<div>'
        '<div class="derma-brand-wordmark" style="font-size:1.35rem;">dermaAI</div>'
        '<div class="derma-brand-sub">Skin Intelligence</div>'
        '</div>'
        '</div>'
    )
    compact_brand = (
        '<div class="derma-brand-mark" title="dermaAI · Skin Intelligence" aria-label="dermaAI">'
        '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<path d="M12 3C12 3 17.5 9.4 17.5 13.8C17.5 16.9 15.0 19.5 12 19.5C9.0 19.5 6.5 16.9 6.5 13.8C6.5 9.4 12 3 12 3Z" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="12" cy="14" r="1.5" fill="#D6B75C"/>'
        '</svg>'
        '</div>'
    )

    expanded_profile = ""
    compact_avatar = ""
    if token and user:
        raw_name = user.get("full_name") or user.get("username") or "Member"
        display_name = html.escape(raw_name)
        username = html.escape(user.get("username") or "")
        initials = html.escape(_user_initials(raw_name))
        safe_title = html.escape(f"{raw_name} (@{username})")
        expanded_profile = (
            f'<div class="derma-user-pill" style="margin-top:0.35rem;padding:0.5rem 0.65rem;">'
            f'<div class="derma-user-avatar">{initials}</div>'
            f'<div style="min-width:0;">'
            f'<div style="font-size:0.86rem;font-weight:700;color:#150604;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{display_name}</div>'
            f'<div style="font-size:0.74rem;color:#6C5850;">@{username}</div>'
            f'</div></div>'
        )
        compact_avatar = f'<div class="derma-user-avatar" title="{safe_title}">{initials}</div>'

    st.html(
        f'<div class="derma-sidebar-footer-anchor">'
        f'<div class="derma-footer-expanded">{expanded_brand}{expanded_profile}</div>'
        f'<div class="derma-footer-collapsed">{compact_brand}{compact_avatar}</div>'
        f'</div>'
    )


def _render_custom_sidebar(current_url_path: str) -> str | None:
    """Render the client-side collapsible BranchedMenu sidebar with zero rerun on toggle."""
    active_key = resolve_active_key(current_url_path)
    selected_route: str | None = None

    with st.sidebar:
        st.html('<span class="derma-sidebar-custom-marker derma-sidebar-marker-only" style="display:none;"></span>')
        selected_route = render_branched_menu_nav(active_key)
        _render_sidebar_footer()

    return selected_route


def _render_authenticated_header_bar(current_url_path: str) -> None:
    """Render the authenticated top-right circular profile icon with User Profile and Logout."""
    user = st.session_state.get("auth_user") or {}
    raw_name = user.get("full_name") or user.get("username") or "Member"
    initials = _user_initials(raw_name)
    safe_name = html.escape(raw_name)
    safe_username = html.escape(user.get("username") or "")
    safe_email = html.escape(user.get("email") or "")

    h_left, h_avatar = st.columns([6.8, 0.85], vertical_alignment="center", gap="small")
    with h_left:
        st.html(
            '<span class="derma-global-header-anchor" style="display:none;"></span>'
            '<div class="derma-top-header-kicker">dermaAI · Personalized Skincare Studio</div>'
        )
    with h_avatar:
        st.html('<span class="derma-avatar-popover-anchor" style="display:none;"></span>')
        with st.popover(initials, help=raw_name, key="header_profile_popover"):
            st.html(
                f'<div style="padding:0.15rem 0 0.45rem 0;border-bottom:1px solid #E5D9C8;margin-bottom:0.45rem;">'
                f'<div style="font-size:0.94rem;font-weight:700;color:#150604;">{safe_name}</div>'
                f'<div style="font-size:0.78rem;color:#6C5850;">@{safe_username}'
                f'{f" · {safe_email}" if safe_email else ""}</div>'
                f'</div>'
            )
            if st.button("User Profile", key="header_menu_profile", use_container_width=True):
                prof_ref = st.session_state.get("page_refs", {}).get("skin_profile")
                if prof_ref is not None:
                    st.switch_page(prof_ref)
            if st.button("Logout", key="header_menu_logout", type="primary", use_container_width=True):
                clear_auth_session()
                st.rerun()


def _render_authenticated_profile_popover() -> None:
    """Render the existing circular profile popover pinned in the top-right slot of the horizontal nav bar."""
    user = st.session_state.get("auth_user") or {}
    raw_name = user.get("full_name") or user.get("username") or "Member"
    initials = _user_initials(raw_name)
    safe_name = html.escape(raw_name)
    safe_username = html.escape(user.get("username") or "")
    safe_email = html.escape(user.get("email") or "")

    st.html('<span class="derma-avatar-popover-anchor" style="display:none;"></span>')
    with st.popover(initials, help=raw_name, key="header_profile_popover"):
        st.html(
            f'<div style="padding:0.15rem 0 0.45rem 0;border-bottom:1px solid #EADDD6;margin-bottom:0.45rem;">'
            f'<div style="font-size:0.94rem;font-weight:700;color:#150604;">{safe_name}</div>'
            f'<div style="font-size:0.78rem;color:#655B57;">@{safe_username}'
            f'{f" · {safe_email}" if safe_email else ""}</div>'
            f'</div>'
        )
        if st.button("User Profile", key="header_menu_profile", use_container_width=True):
            prof_ref = st.session_state.get("page_refs", {}).get("skin_profile")
            if prof_ref is not None:
                st.switch_page(prof_ref)
        if st.button("Settings & Privacy", key="header_menu_settings", use_container_width=True):
            settings_ref = st.session_state.get("page_refs", {}).get("settings")
            if settings_ref is not None:
                st.switch_page(settings_ref)
        if st.button("Logout", key="header_menu_logout", type="primary", use_container_width=True):
            clear_auth_session()
            st.rerun()


def main() -> None:
    """Configure page styling and enforce strict authentication-based routing."""
    st.set_page_config(
        page_title="dermaAI — Luxury Skincare Intelligence",
        page_icon=":material/spa:",
        layout="wide",
    )
    _init_session_state()
    _restore_session_from_cookie()
    inject_theme_css()

    is_authenticated = bool(st.session_state.get("auth_token"))

    if not is_authenticated:
        inject_public_layout_css()
        public_pages = [
            st.Page(
                render_landing_page,
                title="Home",
                icon=":material/home:",
                default=True,
                url_path="home",
            ),
            st.Page(
                render_login_page,
                title="Login",
                icon=":material/login:",
                url_path="login",
            ),
            st.Page(
                render_signup_page,
                title="Sign Up",
                icon=":material/person_add:",
                url_path="signup",
            ),
        ]
        st.session_state["public_page_refs"] = {
            "home": public_pages[0],
            "login": public_pages[1],
            "signup": public_pages[2],
        }
        st.session_state["page_refs"] = {}

        nav = st.navigation(public_pages, position="hidden")
        current_path = getattr(nav, "url_path", "home")
        if st.session_state.pop("_just_logged_out", False) and current_path != "home":
            st.switch_page(public_pages[0])
        nav.run()
        _sync_auth_cookie()
        if nav != public_pages[0] and current_path not in ("", "home"):
            render_light_tunnel_background()
        install_glossy_card_hover()
        return

    # --- Authenticated DermaAI Studio Navigation (All Existing Features Preserved) ---
    authenticated_pages = {
        "Discover": [
            st.Page(
                render_dashboard_page,
                title="Home & Dashboard",
                icon=":material/home:",
                default=True,
                url_path="dashboard",
            ),
            st.Page(
                render_ai_chatbot_page,
                title="AI Chatbot",
                icon=":material/chat_bubble_outline:",
                url_path="ai-chatbot",
            ),
        ],
        "Skin Studio": [
            st.Page(
                render_skin_analysis_page,
                title="Skin Analysis",
                icon=":material/face:",
                url_path="skin-analysis",
            ),
            st.Page(
                render_analysis_results_page,
                title="Analysis Results",
                icon=":material/bar_chart:",
                url_path="analysis-results",
            ),
            st.Page(
                render_progress_tracker_page,
                title="Progress Tracker",
                icon=":material/trending_up:",
                url_path="progress-tracker",
            ),
        ],
        "Rituals & Care": [
            st.Page(
                render_skin_profile_page,
                title="Skin Profile",
                icon=":material/spa:",
                url_path="skin-profile",
            ),
            st.Page(
                render_recommendations_page,
                title="Recommendations",
                icon=":material/shopping_bag:",
                url_path="recommendations",
            ),
            st.Page(
                render_skincare_routine_page,
                title="Skincare Routine",
                icon=":material/wb_sunny:",
                url_path="skincare-routine",
            ),
            st.Page(
                render_ingredient_explorer_page,
                title="Ingredient Explorer",
                icon=":material/science:",
                url_path="ingredients",
            ),
        ],
        "Account": [
            st.Page(
                render_settings_page,
                title="Settings & Privacy",
                icon=":material/settings:",
                url_path="settings",
            ),
        ],
    }

    st.session_state["public_page_refs"] = {}
    st.session_state["page_refs"] = {
        "dashboard": authenticated_pages["Discover"][0],
        "ai_chatbot": authenticated_pages["Discover"][1],
        "skin_analysis": authenticated_pages["Skin Studio"][0],
        "analysis_results": authenticated_pages["Skin Studio"][1],
        "progress_tracker": authenticated_pages["Skin Studio"][2],
        "skin_profile": authenticated_pages["Rituals & Care"][0],
        "recommendations": authenticated_pages["Rituals & Care"][1],
        "skincare_routine": authenticated_pages["Rituals & Care"][2],
        "ingredient_explorer": authenticated_pages["Rituals & Care"][3],
        "settings": authenticated_pages["Account"][0],
    }

    nav = st.navigation(authenticated_pages, position="hidden")
    current_path = getattr(nav, "url_path", "dashboard")
    if st.session_state.pop("_just_authenticated", False) and current_path != "dashboard":
        st.switch_page(authenticated_pages["Discover"][0])

    selected_route = render_authenticated_top_nav(current_path)
    if selected_route == LOGOUT_ACTION:
        clear_auth_session()
        st.rerun()
    elif selected_route:
        target_page = st.session_state["page_refs"].get(selected_route)
        if target_page is not None and selected_route != resolve_active_key(current_path):
            st.switch_page(target_page)

    _render_authenticated_profile_popover()
    nav.run()

    _sync_auth_cookie()
    render_ambient_page_decor()
    render_light_tunnel_background()
    install_glossy_card_hover()


if __name__ == "__main__":
    main()
