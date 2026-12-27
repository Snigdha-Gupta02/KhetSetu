"""Agent screen: record data by typing, then confirm with Yes or No."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.chat import MAX_MESSAGE_LENGTH
from khetsetu_shared.contracts.common import Language

from app.controllers.chat_controller import ChatController
from app.core.chat_session import ChatSession
from app.views.voice_input import play_spoken_reply, render_voice_input

LANGUAGE_NAMES = {Language.EN: "English", Language.HI: "हिन्दी"}
PLACEHOLDER = "For example: Ramesh, North Field, 50 kg urea, 1350, today"


def render_chat_view(controller: ChatController, chat_session: ChatSession) -> None:
    """Show the conversation, the Yes and No buttons, and the message box."""
    st.header("Chat")
    language = st.selectbox("Language", list(LANGUAGE_NAMES), format_func=LANGUAGE_NAMES.get)
    for speaker, text in chat_session.history():
        st.chat_message(speaker).write(text)
    play_spoken_reply(chat_session)
    error = None
    if chat_session.is_waiting_for_answer():
        error = render_answer_buttons(controller)
    elif message := st.chat_input(PLACEHOLDER, max_chars=MAX_MESSAGE_LENGTH):
        with st.spinner("Thinking"):
            error = controller.send_message(message, language)
        if error is None:
            st.rerun()
    if error is None and not chat_session.is_waiting_for_answer():
        error = render_voice_input(controller, chat_session, language)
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
