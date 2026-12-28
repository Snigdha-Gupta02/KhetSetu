"""Business rules for farmer profiles and their assignment."""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest, Role
from khetsetu_shared.contracts.people import FarmerCreate, FarmerRead
from khetsetu_shared.errors import ConflictError, NotFoundError

from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role
from app.services.farmer_access import FarmerAccessPolicy

logger = logging.getLogger(__name__)

FARMER_NOT_FOUND = "Farmer not found"


class FarmerService:
    """Creates, lists, shows and assigns farmers."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        hasher: PasswordHasher,
        access_policy: FarmerAccessPolicy,
        max_page_size: int,
        on_created: Callable[[UUID], Awaitable[None]] | None = None,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._hasher = hasher
        self._access_policy = access_policy
        self._max_page_size = max_page_size
        self._on_created = on_created

    async def create_farmer(self, actor: Actor, profile: FarmerCreate) -> FarmerRead:
        """Record a farmer assigned to the acting field agent (ENT-2).

        Raises:
            PermissionDeniedError: If the actor is not a field agent.
            ConflictError: If the phone number is already registered.

        """
        require_role(actor, Role.AGENT)
        pin_hash = await self._hasher.hash_secret_async(profile.pin)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.farmers.find_by_phone(profile.phone) is not None:
                raise ConflictError("A farmer with this phone number already exists")
            farmer = await unit_of_work.farmers.add_farmer(profile, pin_hash, actor.id, actor.id)
            created = FarmerRead.model_validate(farmer)
        logger.info("Farmer %s created by %s", created.id, actor.id)
        await self._announce(created.id)
        return created

    async def _announce(self, farmer_id: UUID) -> None:
        if self._on_created is None:
            return
        try:
            await self._on_created(farmer_id)
        except Exception:
            logger.exception("Scheme matching failed for new farmer %s", farmer_id)

    async def list_farmers(self, actor: Actor, page: PageRequest) -> Page[FarmerRead]:
        """List the farmers the actor may see; farmers cannot list."""
        require_role(actor, Role.ADMIN, Role.AGENT)
        require_page_within_limit(page, self._max_page_size)
        agent_id = actor.id if actor.role == Role.AGENT else None
        async with self._unit_of_work_factory() as unit_of_work:
            farmers, total = await unit_of_work.farmers.list_farmers(
                agent_id, page.limit, page.offset
            )
            items = [FarmerRead.model_validate(farmer) for farmer in farmers]
        return Page[FarmerRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def get_farmer(self, actor: Actor, farmer_id: UUID) -> FarmerRead:
        """Return one farmer, or not found if the actor may not see it."""
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await unit_of_work.farmers.find_by_id(farmer_id)
            if farmer is None or not self._access_policy.can_view(actor, farmer):
                raise NotFoundError(FARMER_NOT_FOUND)
            return FarmerRead.model_validate(farmer)

    async def assign_agent(self, actor: Actor, farmer_id: UUID, agent_id: UUID) -> FarmerRead:
        """Assign or reassign a farmer to a field agent; admin only (ACC-3)."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await unit_of_work.farmers.find_by_id(farmer_id)
            if farmer is None:
                raise NotFoundError(FARMER_NOT_FOUND)
            agent = await unit_of_work.users.find_by_id(agent_id)
            if agent is None or agent.role != Role.AGENT:
                raise NotFoundError("Field agent not found")
            await unit_of_work.farmers.update_agent(farmer_id, agent_id)
            farmer.agent_id = agent_id
            updated = FarmerRead.model_validate(farmer)
        logger.info("Farmer %s assigned to %s by %s", farmer_id, agent_id, actor.id)
        return updated
