"""One database transaction exposing the repositories that share it."""

from __future__ import annotations

from contextlib import AsyncExitStack
from types import TracebackType

from khetsetu_shared.database import DatabaseManager

from app.repositories.log_repository import LogRepository
from app.repositories.message_repository import MessageRepository
from app.repositories.thread_repository import ThreadRepository


class DatabaseUnitOfWork:
    """Unit of work backed by the database manager."""

    threads: ThreadRepository
    logs: LogRepository
    messages: MessageRepository

    def __init__(self, database: DatabaseManager) -> None:
        """Remember the manager that opens sessions."""
        self._database = database
        self._stack = AsyncExitStack()

    async def __aenter__(self) -> DatabaseUnitOfWork:
        """Open a session and build the repositories on it."""
        session = await self._stack.enter_async_context(self._database.session())
        self.threads = ThreadRepository(session)
        self.logs = LogRepository(session)
        self.messages = MessageRepository(session)
        return self

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Close the session, committing or rolling back."""
        return await self._stack.__aexit__(error_type, error, traceback)
