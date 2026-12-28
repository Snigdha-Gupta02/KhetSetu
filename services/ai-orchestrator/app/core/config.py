"""Settings of the AI orchestrator, read from the environment and the root .env file."""

from __future__ import annotations

from khetsetu_shared.database import DatabaseSettings
from khetsetu_shared.env import ENV_FILE
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict


class AiSettings(DatabaseSettings):
    """All tunable values of the AI orchestrator."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    internal_api_key: SecretStr
    core_service_url: str
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = ""
    gemini_tts_model: str = ""
    log_level: str = "INFO"
    llm_timeout_seconds: float = 15.0
    llm_retries: int = 1
    upstream_timeout_seconds: float = 10.0
    thread_ttl_minutes: int = 30
