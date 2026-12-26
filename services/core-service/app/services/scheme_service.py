"""Business rules for schemes and their rules (SCH-1 to SCH-3)."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest, Role, SchemeStatus
from khetsetu_shared.contracts.scheme import SchemeCreate, SchemeRead, SchemeRules
from khetsetu_shared.errors import ConflictError, NotFoundError

from app.repositories.scheme_ports import SchemeRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role

logger = logging.getLogger(__name__)

STAFF = (Role.ADMIN, Role.AGENT)
SCHEME_ENTITY = "scheme"


class SchemeService:
    """Adds schemes, keeps their rules and lets an admin approve them."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        on_approved: Callable[[UUID], Awaitable[None]],
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._on_approved = on_approved
        self._max_page_size = max_page_size

    async def create_scheme(self, actor: Actor, data: SchemeCreate) -> SchemeRead:
        """Add a draft scheme; its rules come next."""
        require_role(actor, *STAFF)
        async with self._unit_of_work_factory() as unit_of_work:
            scheme = await unit_of_work.schemes.add_scheme(data, actor.id)
            created = SchemeRead.model_validate(scheme)
            await unit_of_work.audit.record_creation(actor, SCHEME_ENTITY, created.id)
        logger.info("Scheme %s created by %s", created.id, actor.id)
        return created

    async def list_schemes(
        self, actor: Actor, status: SchemeStatus | None, page: PageRequest
    ) -> Page[SchemeRead]:
        """List schemes, optionally of one status."""
        require_role(actor, *STAFF)
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            schemes, total = await unit_of_work.schemes.list_schemes(
                status, page.limit, page.offset
            )
            items = [SchemeRead.model_validate(scheme) for scheme in schemes]
        return Page[SchemeRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def get_scheme(self, actor: Actor, scheme_id: UUID) -> SchemeRead:
        """Return one scheme with the text it was read from."""
        require_role(actor, *STAFF)
        return await self._read(scheme_id)

    async def get_rules(self, actor: Actor, scheme_id: UUID) -> SchemeRules | None:
        """Return the rules of a scheme, or None before any were saved."""
        require_role(actor, *STAFF)
        async with self._unit_of_work_factory() as unit_of_work:
            await self._load(unit_of_work, scheme_id)
            return await unit_of_work.schemes.get_rules(scheme_id)

    async def save_rules(self, actor: Actor, scheme_id: UUID, rules: SchemeRules) -> SchemeRules:
        """Store the rules of a draft scheme.

        Raises:
            ConflictError: If the scheme is no longer a draft.

        """
        require_role(actor, *STAFF)
        async with self._unit_of_work_factory() as unit_of_work:
            scheme = await self._load(unit_of_work, scheme_id)
            if scheme.status != SchemeStatus.DRAFT:
                raise ConflictError("Rules can only be changed while the scheme is a draft")
            await unit_of_work.schemes.save_rules(scheme_id, rules)
        return rules

    async def approve(self, actor: Actor, scheme_id: UUID) -> SchemeRead:
        """Put a draft scheme live and match every farmer (SCH-3, SCH-4).

        Raises:
            ConflictError: If the scheme is not a draft or has no rules.

        """
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            scheme = await self._load(unit_of_work, scheme_id)
            if scheme.status != SchemeStatus.DRAFT:
                raise ConflictError("Only a draft scheme can be approved")
            if await unit_of_work.schemes.get_rules(scheme_id) is None:
                raise ConflictError("Save the rules before approving the scheme")
            await unit_of_work.schemes.set_status(scheme_id, SchemeStatus.APPROVED)
        logger.info("Scheme %s approved by %s", scheme_id, actor.id)
        await self._on_approved(scheme_id)
        return await self._read(scheme_id)

    async def close(self, actor: Actor, scheme_id: UUID) -> SchemeRead:
        """Stop matching a scheme."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            await self._load(unit_of_work, scheme_id)
            await unit_of_work.schemes.set_status(scheme_id, SchemeStatus.CLOSED)
        return await self._read(scheme_id)

    async def _read(self, scheme_id: UUID) -> SchemeRead:
        async with self._unit_of_work_factory() as unit_of_work:
            return SchemeRead.model_validate(await self._load(unit_of_work, scheme_id))

    @staticmethod
    async def _load(unit_of_work: UnitOfWork, scheme_id: UUID) -> SchemeRecord:
        scheme = await unit_of_work.schemes.find_by_id(scheme_id)
        if scheme is None:
            raise NotFoundError("Scheme not found")
        return scheme
