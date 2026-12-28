"""Agent screen: add records by typing or speaking, then confirm with Yes or No."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import Language
from khetsetu_shared.contracts.people import FarmerRead

from app.controllers.chat_controller import ChatController
from app.core.chat_session import ChatSession
from app.views.entry_formats import ENTRY_FORMATS
from app.views.history_view import render_history
from app.views.message_box import render_message_box

LANGUAGE_NAMES = {Language.EN: "English", Language.HI: "हिन्दी"}
PLACEHOLDER = "Type or tap the mic  |  लिखें या माइक दबाएँ"


def render_quick_entry(
    controller: ChatController, chat_session: ChatSession, farmer: FarmerRead
) -> None:
    """Pick what to add, read what is needed, then type or speak it for the chosen farmer."""
    kind = st.radio("What do you want to add?", list(ENTRY_FORMATS), horizontal=True)
    entry_format = ENTRY_FORMATS[kind]
    st.info(entry_format.guide())
    language = st.selectbox("Language", list(LANGUAGE_NAMES), format_func=LANGUAGE_NAMES.get)
    render_history(chat_session)
    if chat_session.is_waiting_for_answer():
        error = render_answer_buttons(controller)
    else:
        error = render_message_box(
            controller, PLACEHOLDER, language, entry_format.opening(farmer.name)
        )
    if error:
        st.error(error)


def render_answer_buttons(controller: ChatController) -> str | None:
    """Show Yes and No; return an error message if answering failed."""
    yes, no = st.columns(2)
    clicked = [
        respond
        for column, label, respond in (
            (yes, "Yes", controller.confirm),
            (no, "No", controller.discard),
        )
        if column.button(label, key=f"answer_{label}")
    ]
    if not clicked:
        return None
    error = clicked[0]()
    if error is None:
        st.rerun()
    return error
