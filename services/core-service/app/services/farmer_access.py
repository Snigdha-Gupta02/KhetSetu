"""Decides who may see or change which farmer's data (ACC-2)."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.errors import NotFoundError, PermissionDeniedError

from app.repositories.ports import FarmerRecord
from app.repositories.unit_of_work import UnitOfWork

FARMER_NOT_FOUND = "Farmer not found"


class FarmerAccessPolicy:
    """Admins see every farmer, agents their assigned farmers, farmers only themselves."""

    def can_view(self, actor: Actor, farmer: FarmerRecord) -> bool:
        """Return True if the actor may see this farmer."""
        if actor.role == Role.ADMIN:
            return True
        if actor.role == Role.AGENT:
            return farmer.agent_id == actor.id
        return farmer.id == actor.id

    def can_edit(self, actor: Actor, farmer: FarmerRecord) -> bool:
        """Return True if the actor is the farmer's assigned field agent."""
        return actor.role == Role.AGENT and farmer.agent_id == actor.id


class FarmerAccessGuard:
    """Loads a farmer only if the actor may see or change it."""

    def __init__(self, policy: FarmerAccessPolicy) -> None:
        """Use the policy that decides access."""
        self._policy = policy

    async def load_for_view(
        self, unit_of_work: UnitOfWork, actor: Actor, farmer_id: UUID
    ) -> FarmerRecord:
        """Return the farmer, or raise not found if the actor may not see it."""
        farmer = await unit_of_work.farmers.find_by_id(farmer_id)
        if farmer is None or not self._policy.can_view(actor, farmer):
            raise NotFoundError(FARMER_NOT_FOUND)
        return farmer

    async def load_for_edit(
        self, unit_of_work: UnitOfWork, actor: Actor, farmer_id: UUID
    ) -> FarmerRecord:
        """Return the farmer, or raise if the actor may not change its data."""
        farmer = await self.load_for_view(unit_of_work, actor, farmer_id)
        if not self._policy.can_edit(actor, farmer):
            raise PermissionDeniedError("Only the assigned field agent can change this data")
        return farmer
