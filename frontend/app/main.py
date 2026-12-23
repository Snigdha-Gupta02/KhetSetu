"""Streamlit entry point: python -m streamlit run app/main.py (from the frontend folder)."""

from __future__ import annotations

import httpx
import streamlit as st

from app.clients.api_client import ApiClient
from app.controllers.login_controller import LoginController
from app.core.config import FrontendSettings
from app.core.session_manager import SessionManager
from app.views.home_view import render_home_view
from app.views.login_view import render_login_view


@st.cache_resource
def build_api_client() -> ApiClient:
    """Create one gateway client shared by all sessions."""
    settings = FrontendSettings()
    http_client = httpx.Client(
        base_url=settings.gateway_url, timeout=settings.request_timeout_seconds
    )
    return ApiClient(http_client)


def main() -> None:
    """Show the login page, or the home page once logged in."""
    st.set_page_config(page_title="KhetSetu")
    session = SessionManager(st.session_state)
    controller = LoginController(build_api_client(), session)
    if session.is_logged_in():
        render_home_view(session, controller)
    else:
        render_login_view(controller)


main()
