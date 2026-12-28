"""One database transaction exposing the repositories that share it."""

from __future__ import annotations

from contextlib import AsyncExitStack
from types import TracebackType
from typing import Protocol

from app.core.database import DatabaseManager
from app.repositories.farmer_repository import FarmerRepository
from app.repositories.ports import FarmerStore, UserStore
from app.repositories.user_repository import UserRepository


class UnitOfWork(Protocol):
    """What services need from a transaction."""

    users: UserStore
    farmers: FarmerStore

    async def __aenter__(self) -> UnitOfWork:
        """Begin the transaction."""
        ...

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Commit on success, roll back on error."""
        ...


class DatabaseUnitOfWork:
    """Unit of work backed by the database manager."""

    users: UserRepository
    farmers: FarmerRepository

    def __init__(self, database: DatabaseManager) -> None:
        """Remember the manager that opens sessions."""
        self._database = database
        self._stack = AsyncExitStack()

    async def __aenter__(self) -> DatabaseUnitOfWork:
        """Open a session and build the repositories on it."""
        session = await self._stack.enter_async_context(self._database.session())
        self.users = UserRepository(session)
        self.farmers = FarmerRepository(session)
        return self

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Close the session, committing or rolling back."""
        return await self._stack.__aexit__(error_type, error, traceback)
