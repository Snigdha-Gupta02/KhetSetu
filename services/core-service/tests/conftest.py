import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.core.config import CoreSettings
from app.core.database import DatabaseManager, to_async_url
from khetsetu_shared.env import ENV_FILE
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import text

TRUNCATE_ALL = (
    "TRUNCATE core.expenses, core.crop_cycles, core.fields, core.crops, "
    "core.season_calendar, core.farmers, core.users CASCADE"
)
SERVICE_ROOT = Path(__file__).resolve().parent.parent


class TestDatabaseSettings(BaseSettings):
    __test__ = False
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")
    test_database_url: str = ""


def build_settings(database_url: str = "postgresql://unused", **overrides) -> CoreSettings:
    values = {"database_url": database_url, "internal_api_key": SecretStr("test-key")}
    return CoreSettings(_env_file=None, **{**values, **overrides})


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL") or TestDatabaseSettings().test_database_url
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    return url


@pytest.fixture(scope="session")
def migrated_database(test_database_url: str) -> str:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", test_database_url)
    command.upgrade(config, "head")
    return test_database_url


@pytest.fixture
async def database(migrated_database: str):
    manager = DatabaseManager(build_settings(migrated_database))
    async with manager.session() as session:
        await session.execute(text(TRUNCATE_ALL))
    yield manager
    await manager.dispose()


@pytest.fixture
def async_test_url(migrated_database: str) -> str:
    return to_async_url(migrated_database)


def build_test_container(store):
    from datetime import timedelta
    from types import SimpleNamespace

    from app.container import ServiceContainer
    from app.core.hasher import PasswordHasher
    from app.services.auth_service import AuthService
    from app.services.farmer_access import FarmerAccessPolicy
    from app.services.farmer_service import FarmerService
    from app.services.lockout_policy import LockoutPolicy
    from app.services.user_service import UserService

    hasher = PasswordHasher()
    policy = LockoutPolicy(3, timedelta(minutes=1))
    unused = SimpleNamespace()
    return ServiceContainer(
        auth=AuthService(store.unit_of_work, hasher, policy),
        users=UserService(store.unit_of_work, hasher, 50),
        farmers=FarmerService(store.unit_of_work, hasher, FarmerAccessPolicy(), 50),
        fields=unused,
        cycles=unused,
        expenses=unused,
        crops=unused,
        seasons=unused,
    )


@pytest.fixture
async def world(database, migrated_database):
    from tests.farm_world import create_world

    return await create_world(database, migrated_database)
