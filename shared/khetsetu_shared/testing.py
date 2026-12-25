"""Test data and helpers used by the tests of more than one service."""

from __future__ import annotations

import os

from pydantic_settings import BaseSettings, SettingsConfigDict

from khetsetu_shared.env import ENV_FILE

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


class _TestDatabaseSettings(BaseSettings):
    __test__ = False
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")
    test_database_url: str = ""


def read_test_database_url() -> str:
    """Return TEST_DATABASE_URL from the environment or the root .env file; empty if unset."""
    return os.environ.get("TEST_DATABASE_URL") or _TestDatabaseSettings().test_database_url
