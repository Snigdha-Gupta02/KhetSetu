"""What every logged-in controller shares."""

from __future__ import annotations

from typing import Generic, TypeVar

from app.core.session_manager import SessionManager

ApiT = TypeVar("ApiT")


class SessionController(Generic[ApiT]):
    """Holds the gateway resources and the current login."""

    def __init__(self, api: ApiT, session: SessionManager) -> None:
        """Receive collaborators; none is created here."""
        self._api = api
        self._session = session

    def _token(self) -> str:
        return self._session.access_token() or ""
