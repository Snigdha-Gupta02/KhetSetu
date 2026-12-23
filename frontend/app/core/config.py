"""Settings of the Streamlit frontend."""

from __future__ import annotations

from khetsetu_shared.env import ENV_FILE
from pydantic_settings import BaseSettings, SettingsConfigDict


class FrontendSettings(BaseSettings):
    """Where the gateway is and how long to wait for it."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    gateway_url: str = "http://127.0.0.1:8000"
    request_timeout_seconds: float = 10.0
