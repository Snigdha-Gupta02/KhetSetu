"""Typed access to the values kept for one logged-in browser session."""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any

from khetsetu_shared.contracts.auth import TokenResponse
from khetsetu_shared.contracts.common import Role

TOKEN_KEY = "access_token"  # noqa: S105
ROLE_KEY = "role"
CHAT_PREFIX = "chat_"


class SessionManager:
    """Reads and writes the login state in Streamlit's session state."""

    def __init__(self, storage: MutableMapping[str, Any]) -> None:
        """Use the given mapping as storage (``st.session_state`` in the app)."""
        self._storage = storage

    def store_login(self, login: TokenResponse) -> None:
        """Remember the token and role after a successful login."""
        self._storage[TOKEN_KEY] = login.access_token
        self._storage[ROLE_KEY] = login.role.value

    def is_logged_in(self) -> bool:
        """Return True if a token is stored."""
        return TOKEN_KEY in self._storage

    def access_token(self) -> str | None:
        """Return the stored token, if any."""
        return self._storage.get(TOKEN_KEY)

    def current_role(self) -> Role | None:
        """Return the role of the logged-in person, if any."""
        role = self._storage.get(ROLE_KEY)
        return Role(role) if role else None

    def clear(self) -> None:
        """Forget the login."""
        self._storage.pop(TOKEN_KEY, None)
        self._storage.pop(ROLE_KEY, None)
        for key in [key for key in self._storage if key.startswith(CHAT_PREFIX)]:
            del self._storage[key]
