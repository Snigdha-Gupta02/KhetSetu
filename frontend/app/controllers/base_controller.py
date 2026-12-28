"""What every logged-in controller shares."""

from __future__ import annotations

from app.clients.farm_api import FarmApi
from app.core.session_manager import SessionManager


class SessionController:
    """Holds the gateway resources and the current login."""

    def __init__(self, farm_api: FarmApi, session: SessionManager) -> None:
        """Receive collaborators; none is created here."""
        self._farm_api = farm_api
        self._session = session

    def _token(self) -> str:
        return self._session.access_token() or ""
