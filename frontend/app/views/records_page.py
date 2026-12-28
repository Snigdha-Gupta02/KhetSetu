"""Agent screen: choose a farmer once, then add records for that farmer."""

from __future__ import annotations

import streamlit as st

from app.controllers.agent_controller import AgentController
from app.controllers.chat_controller import ChatController
from app.controllers.money_controller import MoneyController
from app.core.chat_session import ChatSession
from app.views.entry_forms_view import render_forms_view
from app.views.form_helpers import load_page, pick
from app.views.quick_entry_view import render_quick_entry

FARMER_KEY = "records_farmer"
CHAT_FARMER_KEY = "records_chat_farmer"


def render_records_page(
    agent: AgentController,
    money: MoneyController,
    controller: ChatController,
    chat_session: ChatSession,
) -> None:
    """Show who the records are for, and two ways to add them."""
    st.header("Add records")
    farmer = pick(
        "Adding records for",
        load_page(agent.list_farmers),
        lambda item: f"{item.name} ({item.phone})",
        key=FARMER_KEY,
    )
    if farmer is None:
        st.info("Register a farmer first")
        return
    if st.session_state.get(CHAT_FARMER_KEY) != farmer.id:
        chat_session.clear()
        st.session_state[CHAT_FARMER_KEY] = farmer.id
    chat_tab, forms_tab = st.tabs(["Quick entry (type or speak)", "Forms"])
    with chat_tab:
        render_quick_entry(controller, chat_session, farmer)
    with forms_tab:
        render_forms_view(agent, money, farmer)
