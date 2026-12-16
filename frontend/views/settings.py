"""Page 10: Profile, Privacy, Data Deletion & Account Settings."""

import streamlit as st

from frontend.api_client import APIError
from frontend.components import (
    clear_auth_session,
    get_api_client,
    handle_api_error,
    render_auth_gate,
    render_cosmetic_disclaimer,
    render_page_header,
    render_skeleton_profile,
)


def render_settings_page() -> None:
    """Manage user profile, facial image consent, stored data deletion, and logout."""
    render_page_header(
        "Account",
        "Settings & Privacy",
        "Manage your account details, photo storage consent, and saved history.",
        image_filename="product_cleanser.jpg",
    )
    render_cosmetic_disclaimer()

    if not render_auth_gate("Settings"):
        return

    client = get_api_client()
    skeleton_slot = st.empty()
    with skeleton_slot.container():
        render_skeleton_profile()
    try:
        profile = client.get_profile()
        history = client.get_analysis_history()
    except APIError as exc:
        skeleton_slot.empty()
        handle_api_error(exc)
        return
    skeleton_slot.empty()

    user = profile["user"]
    prefs = profile["preferences"]

    col_left, col_right = st.columns([1.1, 1])

    with col_left:
        with st.container(border=True):
            st.markdown("### Account Information")
            with st.form("account_settings_form"):
                full_name = st.text_input("Full Name", value=user.get("full_name", ""))
                st.text_input("Username", value=user.get("username", ""), disabled=True)
                st.text_input("Email", value=user.get("email", ""), disabled=True)
                default_consent = st.checkbox(
                    "Default consent to store uploaded facial photos (toggleable per upload)",
                    value=bool(prefs.get("image_storage_consent", False)),
                )
                if st.form_submit_button("Save Account Settings", type="primary"):
                    try:
                        updated = client.update_profile(
                            {"full_name": full_name, "image_storage_consent": default_consent}
                        )
                        st.session_state["auth_user"] = updated["user"]
                        st.success("Account settings saved.")
                    except APIError as exc:
                        handle_api_error(exc)

        with st.container(border=True):
            st.markdown("### Saved Allergies & Sensitivities")
            st.markdown(f"**Allergies:** {', '.join(prefs.get('allergies') or []) or 'None declared'}")
            st.markdown(f"**Sensitivities:** {', '.join(prefs.get('sensitivities') or []) or 'None declared'}")
            st.caption("Edit allergies and skin survey answers on the **Skin Profile** page.")

    with col_right:
        with st.container(border=True):
            st.markdown("### Privacy & Data Deletion")
            items = history.get("items", [])
            if not items:
                st.info("No saved skin analysis records to manage.")
            else:
                for item in items:
                    c1, c2 = st.columns([3.2, 1], vertical_alignment="center")
                    with c1:
                        img_note = "Photo stored" if item["image_stored"] else "Scores only"
                        st.markdown(
                            f"**Scan #{item['id']}** · {item['created_at'][:10]} · *{img_note}*"
                        )
                    with c2:
                        if st.button("Delete", key=f"del_analysis_{item['id']}", use_container_width=True):
                            try:
                                del_res = client.delete_analysis(item["id"])
                                if (st.session_state.get("last_analysis") or {}).get("id") == item["id"]:
                                    st.session_state.pop("last_analysis", None)
                                if st.session_state.get("selected_analysis_id") == item["id"]:
                                    st.session_state.pop("selected_analysis_id", None)
                                if isinstance(st.session_state.get("analysis_images"), dict):
                                    st.session_state["analysis_images"].pop(item["id"], None)
                                st.success(del_res["message"])
                                st.rerun()
                            except APIError as exc:
                                handle_api_error(exc)

            st.divider()
            col_clr, col_out = st.columns(2)
            with col_clr:
                if st.button("Clear Saved Chat History", use_container_width=True):
                    try:
                        res = client.clear_chat_history()
                        st.session_state["chat_messages"] = []
                        st.success(res["message"])
                    except APIError as exc:
                        handle_api_error(exc)
            with col_out:
                if st.button("Log Out", type="primary", use_container_width=True):
                    clear_auth_session()
                    st.success("Logged out.")
                    st.rerun()
