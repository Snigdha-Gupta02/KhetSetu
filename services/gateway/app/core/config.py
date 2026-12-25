"""Settings of the gateway, read from the environment and the root .env file."""

from __future__ import annotations

from khetsetu_shared.env import ENV_FILE
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class GatewaySettings(BaseSettings):
    """All tunable values of the gateway."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    jwt_secret: SecretStr
    internal_api_key: SecretStr
    core_service_url: str
    ai_service_url: str = "http://127.0.0.1:8002"
    log_level: str = "INFO"
    token_ttl_seconds: int = 3600
    rate_limit_requests: int = 120
    login_rate_limit_requests: int = 10
    rate_limit_window_seconds: int = 60
    max_request_body_bytes: int = 1_048_576
    request_timeout_seconds: float = 60.0
    upstream_timeout_seconds: float = 10.0
    ai_timeout_seconds: float = 45.0
    max_concurrent_llm_calls: int = 5
    llm_capacity_wait_seconds: float = 2.0
    max_page_size: int = 100
