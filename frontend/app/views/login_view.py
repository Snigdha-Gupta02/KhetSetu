"""Draws the login forms."""

from __future__ import annotations

from collections.abc import Callable

import streamlit as st

from app.controllers.login_controller import LoginController

STAFF_LABEL = "Field agent or admin"
FARMER_LABEL = "Farmer"


def render_login_view(controller: LoginController) -> None:
    """Show the login choice and the matching form."""
    st.title("KhetSetu")
    login_type = st.radio("I am a", [STAFF_LABEL, FARMER_LABEL], horizontal=True)
    if login_type == STAFF_LABEL:
        render_staff_form(controller)
    else:
        render_farmer_form(controller)


def render_staff_form(controller: LoginController) -> None:
    """Show the username and password form."""
    with st.form("staff_login"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        is_submitted = st.form_submit_button("Log in")
    if is_submitted:
        _show_result(lambda: controller.log_in_staff(username, password))


def render_farmer_form(controller: LoginController) -> None:
    """Show the phone number and PIN form."""
    with st.form("farmer_login"):
        phone = st.text_input("Phone number", max_chars=10)
        pin = st.text_input("PIN", type="password", max_chars=6)
        is_submitted = st.form_submit_button("Log in")
    if is_submitted:
        _show_result(lambda: controller.log_in_farmer(phone, pin))


def _show_result(log_in: Callable[[], str | None]) -> None:
    with st.spinner("Logging in"):
        error_message = log_in()
    if error_message:
        st.error(error_message)
    else:
        st.rerun()
