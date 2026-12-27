"""Agent screen: record data by typing, then confirm with Yes or No."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import Language

from app.controllers.chat_controller import ChatController
from app.core.chat_session import ChatSession
from app.views.history_view import render_history
from app.views.message_box import render_message_box

LANGUAGE_NAMES = {Language.EN: "English", Language.HI: "हिन्दी"}
PLACEHOLDER = (
    "Type or tap the mic, for example: Ramesh, North Field, 50 kg urea, 1350, today  |  "
    "लिखें या माइक दबाएँ, जैसे: रमेश, उत्तर खेत, 50 किलो यूरिया, 1350, आज"
)


def render_chat_view(controller: ChatController, chat_session: ChatSession) -> None:
    """Show the conversation, the Yes and No buttons, and the message box."""
    st.header("Chat")
    language = st.selectbox("Language", list(LANGUAGE_NAMES), format_func=LANGUAGE_NAMES.get)
    render_history(chat_session)
    if chat_session.is_waiting_for_answer():
        error = render_answer_buttons(controller)
    else:
        error = render_message_box(controller, PLACEHOLDER, language)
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
