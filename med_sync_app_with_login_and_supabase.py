import streamlit as st

from medsync.auth import SupabaseNotConfigured, get_client, render_login, render_logout
from medsync.ui import render_calculator

try:
    client = get_client()
except SupabaseNotConfigured as exc:
    st.error(str(exc))
    st.stop()

if "user" not in st.session_state:
    render_login(client)
else:
    render_logout()
    render_calculator()
