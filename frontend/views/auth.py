"""Dedicated Split-Screen Authentication Pages (Login & Sign Up)."""

import html
import re

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    get_api_client,
    get_image_data_uri,
    render_public_navbar,
)

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]+$")


def _redirect_to_dashboard() -> None:
    """Clear auth overlay flags and rerun into the authenticated DermaAI dashboard."""
    st.session_state["show_auth_page"] = False
    st.session_state.pop("auth_mode", None)
    st.session_state["_just_authenticated"] = True
    dash_ref = st.session_state.get("page_refs", {}).get("dashboard")
    if dash_ref is not None:
        st.switch_page(dash_ref)
    elif st.session_state.get("_multipage_router"):
        st.rerun()


def _switch_auth_route(target_key: str) -> None:
    """Smoothly switch between the dedicated Login, Sign Up, and Home pages."""
    if target_key == "login":
        st.session_state["auth_mode"] = "login"
    elif target_key == "signup":
        st.session_state["auth_mode"] = "register"
    pub_refs = st.session_state.get("public_page_refs") or {}
    target = pub_refs.get(target_key)
    if target is not None:
        st.switch_page(target)
    st.rerun()


def _show_visitor_auth_error(exc: APIError) -> None:
    """Display clean visitor-facing auth errors without leaking backend or developer details."""
    if exc.status_code == 0:
        st.error("Our studio service is temporarily unavailable. Please try again in a moment.")
    elif exc.status_code >= 500:
        st.error("Unable to complete your request right now. Please try again shortly.")
    else:
        st.error(exc.message)


def _brand_emblem_html() -> str:
    """Return centered minimalist DermaAI droplet mark for the auth card header."""
    return (
        '<div style="display:flex;flex-direction:column;align-items:center;gap:0.35rem;">'
        '<div style="width:44px;height:44px;border-radius:14px;background:linear-gradient(135deg,#B84C4C 0%,#662517 100%);'
        'display:flex;align-items:center;justify-content:center;box-shadow:0 8px 20px rgba(184,76,76,0.22);">'
        '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<path d="M12 3C12 3 17.5 9.4 17.5 13.8C17.5 16.9 15.0 19.5 12 19.5C9.0 19.5 6.5 16.9 6.5 13.8C6.5 9.4 12 3 12 3Z" '
        'stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="12" cy="14" r="1.6" fill="#D6B75C"/>'
        '</svg>'
        '</div>'
        '<div style="font-size:0.7rem;font-weight:700;letter-spacing:0.14em;text-transform:uppercase;color:#6C5850;">'
        'dermaAI · Skin Intelligence'
        '</div>'
        '</div>'
    )


def _render_login_panel() -> None:
    """Render the Login form and mode links wired to `/api/login`."""
    st.html(
        f'<div class="derma-auth-head">'
        f'{_brand_emblem_html()}'
        f'<h1 class="derma-auth-title">Welcome Back</h1>'
        f'<p class="derma-auth-sub">Sign in to continue your personalized skincare ritual.</p>'
        f'</div>'
    )

    with st.form("dedicated_login_form", clear_on_submit=False):
        identifier = st.text_input(
            "Email address or Username",
            placeholder="you@example.com or username",
            key="auth_login_identifier",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter your password",
            key="auth_login_password",
        )
        submitted = st.form_submit_button("Log In", type="primary", use_container_width=True)

    if submitted:
        clean_id = identifier.strip()
        if len(clean_id) < 3:
            st.error("Please enter your email address or username (at least 3 characters).")
        elif not password:
            st.error("Please enter your password.")
        else:
            client = get_api_client()
            try:
                res = client.login(username_or_email=clean_id, password=password)
                st.session_state["auth_token"] = res["access_token"]
                st.session_state["auth_user"] = res["user"]
                st.session_state["_pending_cookie_op"] = ("set", res["access_token"])
                st.session_state["_cookie_checked"] = True
                st.session_state.pop("chat_messages", None)
                display_name = res["user"].get("full_name") or res["user"].get("username") or "back"
                st.session_state["auth_flash_message"] = f"Signed in as {display_name}."
                _redirect_to_dashboard()
            except APIError as exc:
                _show_visitor_auth_error(exc)

    col_sp, col_forgot = st.columns([1.2, 1.0])
    with col_sp:
        st.caption("New to DermaAI?")
    with col_forgot:
        if st.button("Forgot Password?", key="auth_forgot_btn", use_container_width=True):
            st.session_state["auth_mode"] = "forgot"
            st.rerun()

    if st.button("Create a New Account", key="auth_switch_signup", use_container_width=True):
        _switch_auth_route("signup")


def _render_register_panel() -> None:
    """Render the Registration form wired to `/api/register` with validation."""
    st.html(
        f'<div class="derma-auth-head">'
        f'{_brand_emblem_html()}'
        f'<h1 class="derma-auth-title">Begin Your Ritual</h1>'
        f'<p class="derma-auth-sub">Create your account for AI facial analysis and tailored AM/PM routines.</p>'
        f'</div>'
    )

    with st.form("dedicated_register_form", clear_on_submit=False):
        r1_c1, r1_c2 = st.columns(2)
        with r1_c1:
            full_name = st.text_input(
                "Full Name",
                placeholder="Alex Rivera",
                key="auth_reg_fullname",
            )
        with r1_c2:
            username = st.text_input(
                "Username",
                placeholder="alex_skin",
                key="auth_reg_username",
            )
        email = st.text_input(
            "Email Address",
            placeholder="you@example.com",
            key="auth_reg_email",
        )
        r2_c1, r2_c2 = st.columns(2)
        with r2_c1:
            password = st.text_input(
                "Password",
                type="password",
                placeholder="8+ characters",
                key="auth_reg_password",
            )
        with r2_c2:
            confirm_password = st.text_input(
                "Confirm Password",
                type="password",
                placeholder="Repeat password",
                key="auth_reg_confirm",
            )
        submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)

    if submitted:
        clean_name = full_name.strip()
        clean_user = username.strip()
        clean_email = email.strip().lower()
        if not _EMAIL_RE.match(clean_email):
            st.error("Please provide a valid email address.")
        elif len(clean_user) < 3 or not _USERNAME_RE.match(clean_user):
            st.error("Username must be at least 3 characters (letters, digits, '_', '.', '-').")
        elif len(password) < 8:
            st.error("Password must be at least 8 characters long.")
        elif password != confirm_password:
            st.error("Passwords do not match. Please re-enter matching passwords.")
        else:
            client = get_api_client()
            try:
                res = client.register(
                    email=clean_email,
                    username=clean_user,
                    password=password,
                    full_name=clean_name,
                )
                st.session_state["auth_token"] = res["access_token"]
                st.session_state["auth_user"] = res["user"]
                st.session_state["_pending_cookie_op"] = ("set", res["access_token"])
                st.session_state["_cookie_checked"] = True
                st.session_state.pop("chat_messages", None)
                st.session_state["auth_flash_message"] = "Account created! Welcome to DermaAI."
                _redirect_to_dashboard()
            except APIError as exc:
                _show_visitor_auth_error(exc)

    st.caption("Already have an account?")
    if st.button("Login to Existing Account", key="auth_switch_login", use_container_width=True):
        _switch_auth_route("login")


def _render_forgot_panel() -> None:
    """Render honest password-recovery guidance without fabricated reset emails."""
    st.html(
        f'<div class="derma-auth-head">'
        f'{_brand_emblem_html()}'
        f'<h1 class="derma-auth-title">Password Assistance</h1>'
        f'<p class="derma-auth-sub">Account access guidance</p>'
        f'</div>'
    )
    st.info(
        "You can sign in using either your registered email address or username. "
        "If you no longer have your password, you can create a new account to start fresh."
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Back to Login", type="primary", key="auth_forgot_back_login", use_container_width=True):
            st.session_state["auth_mode"] = "login"
            st.rerun()
    with c2:
        if st.button("Create Account", key="auth_forgot_to_reg", use_container_width=True):
            _switch_auth_route("signup")


def _render_split_auth_shell(mode: str, active_nav: str) -> None:
    """Render the animated split-screen auth card with skincare editorial photography."""
    render_public_navbar(active_page=active_nav)

    st.html('<div class="derma-route-animate" style="height:0.2rem;"></div>')

    with st.container(border=True):
        st.html('<span class="derma-auth-anchor" style="display:none;"></span>')
        col_left, col_right = st.columns([1.0, 1.06], gap="large", vertical_alignment="center")

        with col_left:
            if mode == "register":
                _render_register_panel()
            elif mode == "forgot":
                _render_forgot_panel()
            else:
                _render_login_panel()

            st.html(
                '<div style="text-align:center;font-size:0.75rem;color:#8D7C73;margin-top:0.85rem;line-height:1.4;">'
                'Cosmetic &amp; educational skincare guidance only · Private &amp; protected profile'
                '</div>'
            )

        with col_right:
            if mode == "register":
                img_uri = (
                    get_image_data_uri("serum_application_model.jpg")
                    or get_image_data_uri("botanical_ritual.jpg")
                )
                safe_title = html.escape("Your Personal Skin Studio")
                safe_desc = html.escape(
                    "Build a tailored skincare ritual shaped by visual skin insights, ingredient awareness, and daily calm."
                )
            else:
                img_uri = (
                    get_image_data_uri("editorial_cream_model.jpg")
                    or get_image_data_uri("hero_model.jpg")
                )
                safe_title = html.escape("Discover Your Best Skin")
                safe_desc = html.escape(
                    "Explore personalized skincare insights, AI-powered skin analysis and routines designed around your skin."
                )

            st.html(
                f'<div class="derma-auth-hero-card derma-route-animate">'
                f'<img class="derma-auth-hero-img" src="{img_uri}" alt="Luxury natural skincare editorial photography" />'
                f'<div class="derma-auth-hero-overlay">'
                f'<div class="derma-auth-bars" aria-hidden="true">'
                f'<span class="{"derma-auth-bar-active" if mode != "register" else "derma-auth-bar"}"></span>'
                f'<span class="{"derma-auth-bar-active" if mode == "register" else "derma-auth-bar"}"></span>'
                f'<span class="derma-auth-bar"></span>'
                f'</div>'
                f'<h2 class="derma-auth-hero-title">{safe_title}</h2>'
                f'<p class="derma-auth-hero-desc">{safe_desc}</p>'
                f'</div></div>'
            )


def render_login_page() -> None:
    """Render the dedicated split-screen Login page."""
    if st.session_state.get("auth_token"):
        dash_ref = st.session_state.get("page_refs", {}).get("dashboard")
        if dash_ref is not None:
            st.switch_page(dash_ref)
        return

    mode = st.session_state.get("auth_mode", "login")
    if mode not in {"login", "forgot"}:
        mode = "login"
    _render_split_auth_shell(mode=mode, active_nav="login")


def render_signup_page() -> None:
    """Render the dedicated split-screen Sign Up registration page."""
    if st.session_state.get("auth_token"):
        dash_ref = st.session_state.get("page_refs", {}).get("dashboard")
        if dash_ref is not None:
            st.switch_page(dash_ref)
        return

    _render_split_auth_shell(mode="register", active_nav="signup")


def render_auth_page() -> None:
    """Dispatch to Login or Sign Up based on current `auth_mode`."""
    mode = st.session_state.get("auth_mode", "login")
    if mode == "register":
        render_signup_page()
    else:
        render_login_page()
