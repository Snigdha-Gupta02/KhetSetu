import asyncio

import asyncpg
import pytest
from app.core.database import APPLICATION_NAME, build_database
from app.models import User
from khetsetu_shared.contracts.common import Role
from khetsetu_shared.errors import CapacityError, ConflictError, DatabaseError
from sqlalchemy import text

from tests.conftest import build_settings


async def count_open_connections(url: str) -> int:
    raw_url = url.replace("postgresql+asyncpg://", "postgresql://")
    connection = await asyncpg.connect(raw_url)
    try:
        return await connection.fetchval(
            "SELECT count(*) FROM pg_stat_activity WHERE application_name = $1", APPLICATION_NAME
        )
    finally:
        await connection.close()


async def insert_user(database, username: str) -> None:
    async with database.session() as session:
        session.add(User(username=username, password_hash="x", role=Role.AGENT))


async def test_session_commits_and_closes_connection(database, migrated_database):
    await insert_user(database, "committed")
    async with database.session() as session:
        found = await session.scalar(text("SELECT count(*) FROM core.users"))
    assert found == 1
    assert await count_open_connections(migrated_database) == 0


async def test_error_rolls_back_and_closes_connection(database, migrated_database):
    with pytest.raises(RuntimeError):
        async with database.session() as session:
            session.add(User(username="rolled-back", password_hash="x", role=Role.AGENT))
            await session.flush()
            raise RuntimeError("boom")
    async with database.session() as session:
        assert await session.scalar(text("SELECT count(*) FROM core.users")) == 0
    assert await count_open_connections(migrated_database) == 0


async def test_unique_violation_becomes_conflict(database, migrated_database):
    await insert_user(database, "same")
    with pytest.raises(ConflictError):
        await insert_user(database, "same")
    assert await count_open_connections(migrated_database) == 0


async def test_statement_timeout_becomes_database_error(migrated_database):
    manager = build_database(build_settings(migrated_database, db_statement_timeout_ms=100))
    with pytest.raises(DatabaseError):
        async with manager.session() as session:
            await session.execute(text("SELECT pg_sleep(2)"))
    assert await count_open_connections(migrated_database) == 0
    await manager.dispose()


async def test_unreachable_database_becomes_database_error():
    manager = build_database(
        build_settings("postgresql://postgres:x@127.0.0.1:1/none", db_connect_timeout_seconds=1)
    )
    with pytest.raises(DatabaseError):
        async with manager.session() as session:
            await session.execute(text("SELECT 1"))
    await manager.dispose()


async def test_capacity_error_when_all_slots_are_busy(migrated_database):
    manager = build_database(
        build_settings(
            migrated_database, db_max_concurrent_connections=1, db_capacity_wait_seconds=0.1
        )
    )

    async def hold_slot() -> None:
        async with manager.session() as session:
            await session.execute(text("SELECT pg_sleep(0.6)"))

    holder = asyncio.create_task(hold_slot())
    await asyncio.sleep(0.2)
    with pytest.raises(CapacityError):
        async with manager.session():
            pass
    await holder
    assert await count_open_connections(migrated_database) == 0
    await manager.dispose()


async def test_no_connections_remain_after_concurrent_load(migrated_database):
    manager = build_database(
        build_settings(
            migrated_database, db_max_concurrent_connections=3, db_capacity_wait_seconds=30
        )
    )

    async def run_query() -> int:
        async with manager.session() as session:
            return await session.scalar(text("SELECT 1"))

    results = await asyncio.gather(*(run_query() for _ in range(30)))
    assert results == [1] * 30
    assert await count_open_connections(migrated_database) == 0
    await manager.dispose()
