"""Farmer screen: ask farming questions, or ask the field agent."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.advice import MAX_QUESTION_LENGTH
from khetsetu_shared.contracts.common import Language

from app.controllers.chat_controller import ChatController
from app.controllers.inbox_controller import InboxController
from app.core.chat_session import ChatSession
from app.views.form_helpers import report
from app.views.history_view import render_history
from app.views.message_box import render_message_box

PLACEHOLDER = (
    "Type or tap the mic to ask about your crops, soil or water  |  "
    "अपनी फसल, मिट्टी या पानी के बारे में लिखें या माइक दबाकर पूछें"
)
ASK_AGENT_LABEL = "Ask my field agent"


def render_ask_view(
    chat: ChatController, chat_session: ChatSession, inbox: InboxController
) -> None:
    """Show the conversation, a box for the next question and the Ask my field agent button."""
    st.header("Ask")
    if error := chat.load_history():
        st.error(error)
    render_history(chat_session)
    if error := render_message_box(chat, PLACEHOLDER, Language.EN):
        st.error(error)
    question = chat_session.last_question()
    if question and st.button(ASK_AGENT_LABEL, key="ask_agent"):
        report(inbox.ask_agent(question[:MAX_QUESTION_LENGTH]))
