"""Database access for scheme matches."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import MatchResponse, PageRequest
from khetsetu_shared.contracts.scheme import MatchRead
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.eligibility import Verdict
from app.models.farmer_model import Farmer
from app.models.scheme_models import SchemeMatch


class MatchRepository:
    """Reads and writes the scheme_matches table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def save_verdict(self, scheme_id: UUID, farmer_id: UUID, verdict: Verdict) -> None:
        """Create or update a match, keeping the farmer's response."""
        values = {
            "result": verdict.result,
            "reasons": verdict.reasons,
            "missing_fields": verdict.missing_fields,
        }
        statement = insert(SchemeMatch).values(scheme_id=scheme_id, farmer_id=farmer_id, **values)
        statement = statement.on_conflict_do_update(
            constraint="uq_scheme_matches", set_={**values, "updated_at": func.now()}
        )
        await self._session.execute(statement)

    async def list_for_scheme(
        self, scheme_id: UUID, agent_id: UUID | None, page: PageRequest
    ) -> tuple[list[MatchRead], int]:
        """Return one page of matches with farmer names, optionally one agent's, and the total."""
        conditions = [SchemeMatch.scheme_id == scheme_id, Farmer.voided_at.is_(None)]
        if agent_id is not None:
            conditions.append(Farmer.agent_id == agent_id)
        joined = SchemeMatch.farmer_id == Farmer.id
        page = (
            select(SchemeMatch, Farmer.name)
            .join(Farmer, joined)
            .where(*conditions)
            .order_by(Farmer.name, SchemeMatch.id)
            .limit(page.limit)
            .offset(page.offset)
        )
        count = (
            select(func.count()).select_from(SchemeMatch).join(Farmer, joined).where(*conditions)
        )
        rows = (await self._session.execute(page)).all()
        matches = [
            MatchRead(
                scheme_id=match.scheme_id,
                farmer_id=match.farmer_id,
                farmer_name=name,
                result=match.result,
                reasons=match.reasons,
                missing_fields=match.missing_fields,
                response=match.response,
            )
            for match, name in rows
        ]
        return matches, await self._session.scalar(count) or 0

    async def set_response(self, scheme_id: UUID, farmer_id: UUID, response: MatchResponse) -> bool:
        """Store the response; return False if the farmer has no match for the scheme."""
        statement = (
            update(SchemeMatch)
            .where(SchemeMatch.scheme_id == scheme_id, SchemeMatch.farmer_id == farmer_id)
            .values(response=response)
        )
        return (await self._session.execute(statement)).rowcount > 0
