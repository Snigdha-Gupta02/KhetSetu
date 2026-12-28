"""Database access for farmers."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Role
from khetsetu_shared.contracts.people import FarmerCreate
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.login import LoginRecord, LoginState
from app.models.farmer_model import Farmer
from app.repositories.login_state_queries import LoginStateQueries


class FarmerRepository:
    """Reads and writes the farmers table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._login_state = LoginStateQueries(session, Farmer)

    async def add_farmer(
        self, profile: FarmerCreate, pin_hash: str, agent_id: UUID, created_by: UUID
    ) -> Farmer:
        """Insert a farmer and return it."""
        farmer = Farmer(
            **profile.model_dump(exclude={"pin"}),
            pin_hash=pin_hash,
            agent_id=agent_id,
            created_by=created_by,
        )
        self._session.add(farmer)
        await self._session.flush()
        await self._session.refresh(farmer)
        return farmer

    async def find_by_id(self, farmer_id: UUID) -> Farmer | None:
        """Return the active farmer with this id, if any."""
        statement = select(Farmer).where(Farmer.id == farmer_id, Farmer.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def find_by_phone(self, phone: str) -> Farmer | None:
        """Return the active farmer with this phone number, if any."""
        statement = select(Farmer).where(Farmer.phone == phone, Farmer.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def list_farmers(
        self, agent_id: UUID | None, limit: int, offset: int
    ) -> tuple[list[Farmer], int]:
        """Return one page of active farmers, optionally only one agent's, and the total."""
        conditions = [Farmer.voided_at.is_(None)]
        if agent_id is not None:
            conditions.append(Farmer.agent_id == agent_id)
        page = select(Farmer).where(*conditions).order_by(Farmer.created_at, Farmer.id)
        count = select(func.count()).select_from(Farmer).where(*conditions)
        rows = await self._session.scalars(page.limit(limit).offset(offset))
        return list(rows), await self._session.scalar(count) or 0

    async def update_agent(self, farmer_id: UUID, agent_id: UUID) -> None:
        """Assign the farmer to a field agent."""
        statement = update(Farmer).where(Farmer.id == farmer_id).values(agent_id=agent_id)
        await self._session.execute(statement)

    async def find_login_record(self, identifier: str) -> LoginRecord | None:
        """Return the login data of an active farmer."""
        farmer = await self.find_by_phone(identifier)
        if farmer is None:
            return None
        state = LoginState(farmer.failed_login_count, farmer.locked_until)
        return LoginRecord(farmer.id, Role.FARMER, farmer.pin_hash, state)

    async def lock_login_state(self, subject_id: UUID) -> LoginState:
        """Read the failed-login counters and lock the row."""
        return await self._login_state.lock_state(subject_id)

    async def update_login_state(self, subject_id: UUID, state: LoginState) -> None:
        """Store the failed-login counter and lock expiry."""
        await self._login_state.update_state(subject_id, state)
