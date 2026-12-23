from app.core.config import GatewaySettings
from pydantic import SecretStr


def build_settings(**overrides) -> GatewaySettings:
    values = {
        "jwt_secret": SecretStr("s" * 32),
        "internal_api_key": SecretStr("internal-key"),
        "core_service_url": "http://core.test",
    }
    return GatewaySettings(_env_file=None, **{**values, **overrides})
