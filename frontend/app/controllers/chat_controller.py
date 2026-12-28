"""Chat actions, kept apart from how the chat is drawn."""

from __future__ import annotations

from collections.abc import Callable

from khetsetu_shared.contracts.chat import ChatRequest, ChatResponse, ConfirmRequest
from khetsetu_shared.contracts.common import Language
from khetsetu_shared.contracts.voice import AudioClip, VoiceRequest
from pydantic import ValidationError

from app.clients.api_client import ApiError
from app.clients.chat_api import ChatApi
from app.controllers.outcome import INVALID_INPUT_MESSAGE
from app.core.chat_session import ChatSession
from app.core.session_manager import SessionManager

NOT_FOUND_CODE = "NOT_FOUND"
RECORDING_TYPE = "audio/wav"
SPEECH_UNAVAILABLE = (
    "A spoken reply is not available right now, so the answer is shown as text.  |  "
    "अभी आवाज़ में जवाब उपलब्ध नहीं है, इसलिए जवाब लिखकर दिखाया गया है।"
)
RECORDING_REFUSED = "That recording is too long. Please keep it under about 20 seconds."


class ChatController:
    """Sends messages and answers, and keeps the conversation in the session."""

    def __init__(
        self, chat_api: ChatApi, session: SessionManager, chat_session: ChatSession
    ) -> None:
        """Receive collaborators; none is created here."""
        self._chat_api = chat_api
        self._session = session
        self._chat_session = chat_session

    def send_message(self, text: str, language: Language, context: str = "") -> str | None:
        """Send a message after the words the screen adds; return an error, or None on success."""
        full_text = f"{context} {text}".strip()

        def send(token: str) -> ChatResponse:
            request = ChatRequest(
                message=full_text, thread_id=self._chat_session.thread_id(), language=language
            )
            self._chat_session.add_user_message(full_text)
            return self._chat_api.send(token, request)

        return self._run(send)

    def send_voice(self, recording: bytes, language: Language, context: str = "") -> str | None:
        """Send a recording after the words the screen adds; return an error, or None."""
        try:
            request = VoiceRequest(
                audio=AudioClip.from_bytes(recording, RECORDING_TYPE),
                thread_id=self._chat_session.thread_id(),
                language=language,
                context=context,
            )
        except ValidationError:
            return RECORDING_REFUSED

        def send(token: str) -> ChatResponse:
            response = self._chat_api.voice(token, request)
            self._chat_session.add_user_message(f"{context} {response.transcript}".strip())
            self._chat_session.set_speech(response.speech)
            if response.speech is None:
                self._chat_session.set_notice(SPEECH_UNAVAILABLE)
            return response.reply

        return self._run(send)

    def load_history(self) -> str | None:
        """Show earlier messages once per session; return an error message, or None."""
        if self._chat_session.is_history_loaded():
            return None
        try:
            messages = self._chat_api.history(self._session.access_token() or "")
        except ApiError as error:
            return error.message
        self._chat_session.load_history(messages)
        return None

    def confirm(self) -> str | None:
        """Confirm the waiting summary; return an error message, or None on success."""
        return self._respond(
            ConfirmRequest(thread_id=self._chat_session.thread_id(), confirmed=True)
        )

    def discard(self) -> str | None:
        """Discard the waiting summary; return an error message, or None on success."""
        return self._respond(
            ConfirmRequest(thread_id=self._chat_session.thread_id(), confirmed=False)
        )

    def _respond(self, request: ConfirmRequest) -> str | None:
        return self._run(lambda token: self._chat_api.confirm(token, request))

    def _run(self, call: Callable[[str], ChatResponse]) -> str | None:
        try:
            self._chat_session.apply(call(self._session.access_token() or ""))
        except ApiError as error:
            if error.code == NOT_FOUND_CODE:
                self._chat_session.stop_waiting()
            return error.message
        except ValidationError:
            return INVALID_INPUT_MESSAGE
        return None
