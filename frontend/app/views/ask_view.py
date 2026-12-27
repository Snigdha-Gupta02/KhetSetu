"""Farmer screen: ask farming questions, or ask the field agent."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.advice import MAX_QUESTION_LENGTH
from khetsetu_shared.contracts.chat import MAX_MESSAGE_LENGTH
from khetsetu_shared.contracts.common import Language

from app.controllers.chat_controller import ChatController
from app.controllers.inbox_controller import InboxController
from app.core.chat_session import ChatSession
from app.views.form_helpers import report
from app.views.voice_input import play_spoken_reply, render_voice_input

PLACEHOLDER = "Ask about your crops, soil or water, in English or हिन्दी"
ASK_AGENT_LABEL = "Ask my field agent"


def render_ask_view(
    chat: ChatController, chat_session: ChatSession, inbox: InboxController
) -> None:
    """Show the conversation, a box for the next question and the Ask my field agent button."""
    st.header("Ask")
    if error := chat.load_history():
        st.error(error)
    for speaker, text in chat_session.history():
        st.chat_message(speaker).write(text)
    play_spoken_reply(chat_session)
    if message := st.chat_input(PLACEHOLDER, max_chars=MAX_MESSAGE_LENGTH):
        with st.spinner("Thinking"):
            error = chat.send_message(message, Language.EN)
        if error is None:
            st.rerun()
        st.error(error)
    if error := render_voice_input(chat, chat_session, Language.EN):
        st.error(error)
    question = chat_session.last_question()
    if question and st.button(ASK_AGENT_LABEL, key="ask_agent"):
        report(inbox.ask_agent(question[:MAX_QUESTION_LENGTH]))
