"""Database access for users."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Role
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.login import LoginRecord, LoginState
from app.models.user_model import User
from app.repositories.login_state_queries import LoginStateQueries


class UserRepository:
    """Reads and writes the users table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._login_state = LoginStateQueries(session, User)

    async def add_user(
        self, username: str, password_hash: str, role: Role, created_by: UUID | None
    ) -> User:
        """Insert a user and return it."""
        user = User(
            username=username, password_hash=password_hash, role=role, created_by=created_by
        )
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def find_by_id(self, user_id: UUID) -> User | None:
        """Return the active user with this id, if any."""
        statement = select(User).where(User.id == user_id, User.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def find_by_username(self, username: str) -> User | None:
        """Return the active user with this username, if any."""
        statement = select(User).where(User.username == username, User.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def list_agents(self, limit: int, offset: int) -> tuple[list[User], int]:
        """Return one page of active field agents and the total count."""
        active = (User.role == Role.AGENT, User.voided_at.is_(None))
        page = select(User).where(*active).order_by(User.created_at, User.id)
        total = await self._session.scalar(select(func.count()).select_from(User).where(*active))
        rows = await self._session.scalars(page.limit(limit).offset(offset))
        return list(rows), total or 0

    async def find_login_record(self, identifier: str) -> LoginRecord | None:
        """Return the login data of an active user."""
        user = await self.find_by_username(identifier)
        if user is None:
            return None
        state = LoginState(user.failed_login_count, user.locked_until)
        return LoginRecord(user.id, user.role, user.password_hash, state)

    async def lock_login_state(self, subject_id: UUID) -> LoginState:
        """Read the failed-login counters and lock the row."""
        return await self._login_state.lock_state(subject_id)

    async def update_login_state(self, subject_id: UUID, state: LoginState) -> None:
        """Store the failed-login counter and lock expiry."""
        await self._login_state.update_state(subject_id, state)
