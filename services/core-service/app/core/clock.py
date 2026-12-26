"""The date the core service works in."""

from __future__ import annotations

import datetime as dt

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def today_in_india() -> dt.date:
    """Return today's date in India."""
    return dt.datetime.now(IST).date()
