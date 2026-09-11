from __future__ import annotations

import os

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


class SupabaseNotConfigured(RuntimeError):
    pass


def load_config() -> tuple[str, str]:
    try:
        section = st.secrets["supabase"]
        return str(section["url"]), str(section["key"])
    except (KeyError, StreamlitSecretNotFoundError):
        pass
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY")
    if url and key:
        return url, key
    raise SupabaseNotConfigured(
        "Supabase is not configured. Add a [supabase] section with url and key to "
        ".streamlit/secrets.toml (see .streamlit/secrets.toml.example), or set "
        "SUPABASE_URL and SUPABASE_KEY."
    )


@st.cache_resource(show_spinner=False)
def get_client():
    from supabase import create_client

    url, key = load_config()
    return create_client(url, key)


def render_login(client) -> None:
    st.title("Login to Medication Sync App")
    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

    with login_tab:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_password")
        if st.button("Login"):
            try:
                result = client.auth.sign_in_with_password({"email": email, "password": password})
            except Exception as exc:  # noqa: BLE001 - surface the auth API's message
                st.error(f"Login failed: {exc}")
            else:
                if result.user is None:
                    st.error("Login failed: no user returned")
                    return
                st.session_state["user"] = {"id": result.user.id, "email": result.user.email}
                st.rerun()

    with signup_tab:
        new_email = st.text_input("New Email", key="signup_email")
        new_password = st.text_input("New Password", type="password", key="signup_password")
        if st.button("Sign Up"):
            try:
                client.auth.sign_up({"email": new_email, "password": new_password})
            except Exception as exc:  # noqa: BLE001
                st.error(f"Sign-up failed: {exc}")
            else:
                st.success("Sign-up successful! Please check your email to confirm.")


def render_logout() -> None:
    user = st.session_state.get("user", {})
    st.sidebar.write(f"Signed in as **{user.get('email', '')}**")
    # The cached client is shared by every visitor, so its auth session is
    # never treated as the login gate; session_state is. Logout only clears that.
    if st.sidebar.button("Log out"):
        del st.session_state["user"]
        st.rerun()
