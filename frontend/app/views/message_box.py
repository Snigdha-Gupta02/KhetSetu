"""The box people type or speak into."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.chat import MAX_MESSAGE_LENGTH
from khetsetu_shared.contracts.common import Language

from app.controllers.chat_controller import ChatController

SAMPLE_RATE = 16_000


def render_message_box(
    controller: ChatController, placeholder: str, language: Language, context: str = ""
) -> str | None:
    """Show a box with a mic button; send what was typed or spoken and return any error."""
    value = st.chat_input(
        placeholder,
        accept_audio=True,
        audio_sample_rate=SAMPLE_RATE,
        max_chars=MAX_MESSAGE_LENGTH - len(context),
    )
    if value is None:
        return None
    with st.spinner("Listening" if value.audio else "Thinking"):
        if value.audio:
            error = controller.send_voice(value.audio.getvalue(), language, context)
        else:
            error = controller.send_message(value.text, language, context)
    if error is None:
        st.rerun()
    return error
