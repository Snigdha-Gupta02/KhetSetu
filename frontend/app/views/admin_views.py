"""Admin screen: field agents and their farmers."""

from __future__ import annotations

import streamlit as st

from app.controllers.admin_controller import AdminController
from app.views.form_helpers import (
    load_page,
    pick,
    report,
    show_table,
)


def render_agents_view(controller: AdminController) -> None:
    """Create field agents and assign farmers to them."""
    st.header("Field agents")
    with st.form("create_agent", clear_on_submit=True):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Create agent"):
            report(controller.create_agent({"username": username, "password": password}))
    agents = load_page(controller.list_agents)
    show_table(agents, "No field agents yet")
    render_assignment(controller, agents)


def render_assignment(controller: AdminController, agents: list) -> None:
    """Assign or reassign a farmer to an agent."""
    st.subheader("Assign a farmer")
    farmers = load_page(controller.list_farmers)
    farmer = pick("Farmer", farmers, lambda item: f"{item.name} ({item.phone})")
    agent = pick("Agent", agents, lambda item: item.username)
    if farmer and agent and st.button("Assign"):
        report(controller.assign_farmer(farmer.id, agent.id))
