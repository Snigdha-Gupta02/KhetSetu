"""Database access for schemes and their rules."""

from __future__ import annotations

import datetime as dt
from uuid import UUID

from khetsetu_shared.contracts.common import SchemeStatus
from khetsetu_shared.contracts.scheme import SchemeCreate, SchemeRules
from sqlalchemy import or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.scheme_models import Scheme, SchemeRuleSet
from app.repositories.paging import fetch_page

RULE_FIELDS = tuple(SchemeRules.model_fields)


class SchemeRepository:
    """Reads and writes the schemes and scheme_rules tables."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def add_scheme(self, data: SchemeCreate, created_by: UUID) -> Scheme:
        """Insert a draft scheme and return it."""
        scheme = Scheme(created_by=created_by, status=SchemeStatus.DRAFT, **data.model_dump())
        self._session.add(scheme)
        await self._session.flush()
        await self._session.refresh(scheme)
        return scheme

    async def find_by_id(self, scheme_id: UUID) -> Scheme | None:
        """Return the active scheme with this id, if any."""
        statement = select(Scheme).where(Scheme.id == scheme_id, Scheme.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def list_schemes(
        self, status: SchemeStatus | None, limit: int, offset: int
    ) -> tuple[list[Scheme], int]:
        """Return one page of schemes, optionally of one status, and the total."""
        conditions = [] if status is None else [Scheme.status == status]
        return await fetch_page(self._session, Scheme, conditions, limit, offset)

    async def list_open_approved(self, today: dt.date) -> list[Scheme]:
        """Return approved schemes whose deadline has not passed."""
        statement = select(Scheme).where(
            Scheme.status == SchemeStatus.APPROVED,
            Scheme.voided_at.is_(None),
            or_(Scheme.deadline.is_(None), Scheme.deadline >= today),
        )
        return list((await self._session.scalars(statement)).all())

    async def set_status(self, scheme_id: UUID, status: SchemeStatus) -> None:
        """Change the status of a scheme."""
        await self._session.execute(
            update(Scheme).where(Scheme.id == scheme_id).values(status=status)
        )

    async def save_rules(self, scheme_id: UUID, rules: SchemeRules) -> None:
        """Create or replace the rules of a scheme."""
        values = rules.model_dump(mode="json")
        statement = insert(SchemeRuleSet).values(scheme_id=scheme_id, **values)
        statement = statement.on_conflict_do_update(
            index_elements=[SchemeRuleSet.scheme_id], set_=values
        )
        await self._session.execute(statement)

    async def get_rules(self, scheme_id: UUID) -> SchemeRules | None:
        """Return the rules of a scheme, or None if none were saved."""
        row = await self._session.get(SchemeRuleSet, scheme_id)
        if row is None:
            return None
        return SchemeRules.model_validate({name: getattr(row, name) for name in RULE_FIELDS})
