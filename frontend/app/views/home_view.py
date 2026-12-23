"""Draws the page shown after login."""

from __future__ import annotations

import streamlit as st

from app.controllers.login_controller import LoginController
from app.core.session_manager import SessionManager


def render_home_view(session: SessionManager, controller: LoginController) -> None:
    """Show who is logged in and a logout button."""
    role = session.current_role()
    st.title("KhetSetu")
    st.success(f"Logged in as {role.value.lower() if role else 'user'}")
    if st.sidebar.button("Log out"):
        controller.log_out()
        st.rerun()
