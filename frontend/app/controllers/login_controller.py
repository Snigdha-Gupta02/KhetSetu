"""Login actions, kept apart from how the forms are drawn."""

from __future__ import annotations

from collections.abc import Callable

from khetsetu_shared.contracts.auth import TokenResponse
from pydantic import ValidationError

from app.clients.api_client import ApiClient, ApiError
from app.core.session_manager import SessionManager

INVALID_INPUT_MESSAGE = "Please check the details you entered"


class LoginController:
    """Logs a person in and stores the result in the session."""

    def __init__(self, api_client: ApiClient, session: SessionManager) -> None:
        """Receive collaborators; none is created here."""
        self._api_client = api_client
        self._session = session

    def log_in_staff(self, username: str, password: str) -> str | None:
        """Log in an admin or field agent; return an error message, or None on success."""
        return self._attempt(lambda: self._api_client.login_staff(username, password))

    def log_in_farmer(self, phone: str, pin: str) -> str | None:
        """Log in a farmer; return an error message, or None on success."""
        return self._attempt(lambda: self._api_client.login_farmer(phone, pin))

    def log_out(self) -> None:
        """Forget the current login."""
        self._session.clear()

    def _attempt(self, login: Callable[[], TokenResponse]) -> str | None:
        try:
            self._session.store_login(login())
        except ApiError as error:
            return error.message
        except ValidationError:
            return INVALID_INPUT_MESSAGE
        return None
