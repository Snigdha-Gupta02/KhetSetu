from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.container import Adapters, ServiceContainer, build_services
from app.core.config import AiSettings
from app.core.database import build_database
from khetsetu_shared.testing import read_test_database_url
from pydantic import SecretStr
from sqlalchemy import text

from tests.fakes import FakeTools, FakeVoice, ManualTime, MemoryStore, ScriptedLlm


def build_settings(database_url: str = "postgresql://unused", **overrides) -> AiSettings:
    values = {
        "database_url": database_url,
        "internal_api_key": SecretStr("test-key"),
        "core_service_url": "http://core.test",
    }
    return AiSettings(_env_file=None, **{**values, **overrides})


@dataclass
class Flow:
    container: ServiceContainer
    llm: ScriptedLlm
    tools: FakeTools
    store: MemoryStore
    time: ManualTime
    voice: FakeVoice


def make_flow(llm: ScriptedLlm, tools: FakeTools, voice: FakeVoice | None = None) -> Flow:
    time = ManualTime()
    store = MemoryStore(time)
    voice = voice or FakeVoice()
    adapters = Adapters(llm, tools, store.unit_of_work, voice)
    container = build_services(adapters, build_settings(), time)
    return Flow(container, llm, tools, store, time, voice)


@pytest.fixture
def flow_factory():
    return make_flow


SERVICE_ROOT = Path(__file__).resolve().parent.parent
TRUNCATE_ALL = "TRUNCATE ai.agent_logs, ai.chat_threads, ai.chat_messages"


@pytest.fixture(scope="session")
def migrated_database() -> str:
    url = read_test_database_url()
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    command.upgrade(config, "head")
    return url


@pytest.fixture
async def database(migrated_database: str):
    manager = build_database(build_settings(migrated_database))
    async with manager.session() as session:
        await session.execute(text(TRUNCATE_ALL))
    yield manager
    await manager.dispose()
