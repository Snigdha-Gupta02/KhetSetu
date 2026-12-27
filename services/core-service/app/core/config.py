"""Settings of the core service, read from the environment and the root .env file."""

from __future__ import annotations

from khetsetu_shared.database import DatabaseSettings
from khetsetu_shared.env import ENV_FILE
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict


class CoreSettings(DatabaseSettings):
    """All tunable values of the core service."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    internal_api_key: SecretStr
    log_level: str = "INFO"
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    max_page_size: int = 100
    reminder_days_before: int = 30
    second_reminder_days_before: int = 7
