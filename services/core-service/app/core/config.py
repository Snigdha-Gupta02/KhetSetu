"""Settings of the core service, read from the environment and the root .env file."""

from __future__ import annotations

from khetsetu_shared.env import ENV_FILE
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class CoreSettings(BaseSettings):
    """All tunable values of the core service."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str
    internal_api_key: SecretStr
    log_level: str = "INFO"
    db_max_concurrent_connections: int = 10
    db_capacity_wait_seconds: float = 2.0
    db_connect_timeout_seconds: float = 5.0
    db_statement_timeout_ms: int = 10000
    db_lock_timeout_ms: int = 5000
    db_idle_in_transaction_timeout_ms: int = 10000
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    max_page_size: int = 100
