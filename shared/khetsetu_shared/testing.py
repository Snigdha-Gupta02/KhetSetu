"""Test data and helpers used by the tests of more than one service."""

from __future__ import annotations

FARMER_BODY = {
    "name": "Ramesh",
    "phone": "9876543210",
    "pin": "1234",
    "village": "Rampur",
    "district": "Meerut",
    "state": "Uttar Pradesh",
    "language": "HI",
    "age": 42,
    "gender": "MALE",
    "social_category": "OBC",
    "land_ownership": "OWNED",
    "total_land_acres": "3.50",
}


class ManualClock:
    """A clock in seconds that only moves when the test moves it."""

    def __init__(self, now: float = 0.0) -> None:
        """Start at the given time."""
        self.now = now

    def __call__(self) -> float:
        """Return the current time."""
        return self.now
