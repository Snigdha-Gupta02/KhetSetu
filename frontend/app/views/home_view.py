"""Draws the page shown after login."""

from __future__ import annotations

import streamlit as st

from app.core.session_manager import SessionManager


def render_home_view(session: SessionManager) -> None:
    """Show who is logged in."""
    role = session.current_role()
    st.title("KhetSetu")
    st.success(f"Logged in as {role.value.lower() if role else 'user'}")
