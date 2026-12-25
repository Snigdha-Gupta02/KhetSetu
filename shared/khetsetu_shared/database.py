"""Database connections: no pooling, bounded concurrency, timeouts, safe cleanup."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from enum import Enum as PythonEnum

from pydantic_settings import BaseSettings
from sqlalchemy import Enum
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from khetsetu_shared.errors import CapacityError, ConflictError, DatabaseError

logger = logging.getLogger(__name__)

DEFAULT_ENUM_LENGTH = 16
SYNC_URL_PREFIX = "postgresql://"
ASYNC_URL_PREFIX = "postgresql+asyncpg://"


def to_async_url(database_url: str) -> str:
    """Return the URL with the asyncpg driver selected."""
    if database_url.startswith(SYNC_URL_PREFIX):
        return ASYNC_URL_PREFIX + database_url.removeprefix(SYNC_URL_PREFIX)
    return database_url


def enum_column(enum_class: type[PythonEnum], length: int = DEFAULT_ENUM_LENGTH) -> Enum:
    """Store an enum as a short string with a check on allowed values."""
    return Enum(enum_class, native_enum=False, length=length)


class DatabaseSettings(BaseSettings):
    """Connection and limit values every data-owning service reads."""

    database_url: str
    db_max_concurrent_connections: int = 10
    db_capacity_wait_seconds: float = 2.0
    db_connect_timeout_seconds: float = 5.0
    db_statement_timeout_ms: int = 10000
    db_lock_timeout_ms: int = 5000
    db_idle_in_transaction_timeout_ms: int = 10000


class DatabaseManager:
    """Hands out short-lived sessions; every connection is closed after use."""

    def __init__(self, settings: DatabaseSettings, schema: str, application_name: str) -> None:
        """Build the engine and the concurrency limit from settings."""
        self._capacity_wait_seconds = settings.db_capacity_wait_seconds
        self._semaphore = asyncio.Semaphore(settings.db_max_concurrent_connections)
        self._engine = create_async_engine(
            to_async_url(settings.database_url),
            poolclass=NullPool,
            connect_args={
                "timeout": settings.db_connect_timeout_seconds,
                "server_settings": {
                    "search_path": schema,
                    "application_name": application_name,
                    "statement_timeout": str(settings.db_statement_timeout_ms),
                    "lock_timeout": str(settings.db_lock_timeout_ms),
                    "idle_in_transaction_session_timeout": str(
                        settings.db_idle_in_transaction_timeout_ms
                    ),
                },
            },
        )
        self._session_factory = async_sessionmaker(self._engine, expire_on_commit=False)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        """Open a transaction that commits on success and rolls back on any error.

        Raises:
            CapacityError: If no connection slot frees up in time.
            ConflictError: If a database constraint rejects the data.
            DatabaseError: If the database fails or times out.

        """
        await self._acquire_slot()
        try:
            async with self._session_factory() as session, session.begin():
                yield session
        except IntegrityError as error:
            raise ConflictError("The record conflicts with existing data") from error
        except (SQLAlchemyError, OSError, TimeoutError) as error:
            logger.error("Database operation failed")
            raise DatabaseError("Database operation failed") from error
        finally:
            self._semaphore.release()

    async def dispose(self) -> None:
        """Release engine resources at shutdown."""
        await self._engine.dispose()

    async def _acquire_slot(self) -> None:
        try:
            await asyncio.wait_for(self._semaphore.acquire(), self._capacity_wait_seconds)
        except TimeoutError as error:
            raise CapacityError("The service is busy, please retry shortly") from error
