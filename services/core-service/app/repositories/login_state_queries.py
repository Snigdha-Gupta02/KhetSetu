"""Login counter queries shared by every table that has login columns."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.errors import NotFoundError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.login import LoginState
from app.models.base import LoginGuardMixin, RecordMixin


class LoginStateQueries:
    """Reads, locks and updates the failed-login counters of one table."""

    def __init__(self, session: AsyncSession, model: type[RecordMixin | LoginGuardMixin]) -> None:
        """Use the session of the unit of work and the table's model."""
        self._session = session
        self._model = model

    async def lock_state(self, subject_id: UUID) -> LoginState:
        """Read the counters and hold a row lock until the transaction ends."""
        statement = (
            select(self._model.failed_login_count, self._model.locked_until)
            .where(self._model.id == subject_id)
            .with_for_update()
        )
        row = (await self._session.execute(statement)).one_or_none()
        if row is None:
            raise NotFoundError("Account not found")
        return LoginState(row.failed_login_count, row.locked_until)

    async def update_state(self, subject_id: UUID, state: LoginState) -> None:
        """Store the counters."""
        statement = (
            update(self._model)
            .where(self._model.id == subject_id)
            .values(failed_login_count=state.failed_login_count, locked_until=state.locked_until)
        )
        await self._session.execute(statement)
