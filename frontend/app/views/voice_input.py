"""Speaking to the assistant: a recorder, and the spoken reply."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import Language

from app.controllers.chat_controller import ChatController
from app.core.chat_session import ChatSession

RECORDER_LABEL = "Or speak your question"
SAMPLE_RATE = 16_000


def render_voice_input(
    controller: ChatController, chat_session: ChatSession, language: Language
) -> str | None:
    """Show a recorder; send the recording when there is one and return any error message."""
    recording = st.audio_input(
        RECORDER_LABEL, sample_rate=SAMPLE_RATE, key=chat_session.recorder_key()
    )
    if recording is None:
        return None
    with st.spinner("Listening"):
        error = controller.send_voice(recording.getvalue(), language)
    chat_session.reset_recorder()
    if error is None:
        st.rerun()
    return error


def play_spoken_reply(chat_session: ChatSession) -> None:
    """Play the latest spoken reply once."""
    speech = chat_session.take_speech()
    if speech is not None:
        st.audio(speech.to_bytes(), format=speech.mime_type, autoplay=True)
