"""The time the orchestrator works in."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

Clock = Callable[[], datetime]


def now_in_india() -> datetime:
    """Return the current time in India."""
    return datetime.now(IST)
