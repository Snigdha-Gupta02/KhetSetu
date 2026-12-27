"""Chat actions, kept apart from how the chat is drawn."""

from __future__ import annotations

from collections.abc import Callable

from khetsetu_shared.contracts.chat import ChatRequest, ChatResponse, ConfirmRequest
from khetsetu_shared.contracts.common import Language
from pydantic import ValidationError

from app.clients.api_client import ApiError
from app.clients.chat_api import ChatApi
from app.controllers.outcome import INVALID_INPUT_MESSAGE
from app.core.chat_session import ChatSession
from app.core.session_manager import SessionManager

NOT_FOUND_CODE = "NOT_FOUND"


class ChatController:
    """Sends messages and answers, and keeps the conversation in the session."""

    def __init__(
        self, chat_api: ChatApi, session: SessionManager, chat_session: ChatSession
    ) -> None:
        """Receive collaborators; none is created here."""
        self._chat_api = chat_api
        self._session = session
        self._chat_session = chat_session

    def send_message(self, text: str, language: Language) -> str | None:
        """Send a message; return an error message, or None on success."""

        def send(token: str) -> ChatResponse:
            request = ChatRequest(
                message=text, thread_id=self._chat_session.thread_id(), language=language
            )
            self._chat_session.add_user_message(text)
            return self._chat_api.send(token, request)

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
