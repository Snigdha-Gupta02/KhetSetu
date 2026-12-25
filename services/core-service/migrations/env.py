"""Alembic environment for the core schema."""

import asyncio

from alembic import context
from app.core.config import CoreSettings
from app.core.constants import SCHEMA_NAME
from app.models import Base
from khetsetu_shared.database import to_async_url
from sqlalchemy import text
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

config = context.config


def resolve_database_url() -> str:
    """Use the URL set by the caller, otherwise the one from settings."""
    return to_async_url(config.get_main_option("sqlalchemy.url") or CoreSettings().database_url)


def run_migrations(connection: Connection) -> None:
    """Run all pending migrations on one connection."""
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        version_table_schema=SCHEMA_NAME,
        include_schemas=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Create the schema, then migrate."""
    engine = create_async_engine(resolve_database_url(), poolclass=NullPool)
    async with engine.connect() as connection:
        await connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME}"))
        await connection.commit()
        await connection.run_sync(run_migrations)
    await engine.dispose()


asyncio.run(run_async_migrations())
