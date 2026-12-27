"""The conversation as shown on screen: text, or audio for replies given by voice."""

from __future__ import annotations

import streamlit as st

from app.core.chat_session import ChatSession

CLEAR_LABEL = "Clear chat"


def render_history(chat_session: ChatSession) -> None:
    """Show the messages, a spoken reply as audio, and a button to clear the chat."""
    if chat_session.history() and st.button(CLEAR_LABEL, key="clear_chat"):
        chat_session.clear()
        st.rerun()
    fresh = chat_session.take_fresh_index()
    for index, (speaker, text) in enumerate(chat_session.history()):
        message = st.chat_message(speaker)
        clip = chat_session.spoken_reply(index)
        if clip is None:
            message.write(text)
        else:
            message.audio(clip.to_bytes(), format=clip.mime_type, autoplay=index == fresh)
    if notice := chat_session.take_notice():
        st.info(notice)
