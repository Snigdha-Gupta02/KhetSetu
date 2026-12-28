"""Request id kept in a context variable so logs and calls can carry it."""

from __future__ import annotations

import re
import uuid
from contextvars import ContextVar

REQUEST_ID_HEADER = "X-Request-ID"
NO_REQUEST_ID = "-"
_VALID_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")

_request_id: ContextVar[str] = ContextVar("request_id", default=NO_REQUEST_ID)


def generate_request_id() -> str:
    """Create a new request id."""
    return uuid.uuid4().hex


def accept_request_id(candidate: str | None) -> str:
    """Return the candidate if it looks safe, otherwise a new id."""
    if candidate is not None and _VALID_REQUEST_ID.fullmatch(candidate):
        return candidate
    return generate_request_id()


def set_request_id(request_id: str) -> None:
    """Store the id for the current request."""
    _request_id.set(request_id)


def get_request_id() -> str:
    """Return the id of the current request, or a dash outside a request."""
    return _request_id.get()
