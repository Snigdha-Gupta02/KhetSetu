"""Decides who may see which farmer (ACC-2)."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Actor, Role

from app.repositories.ports import FarmerRecord


class FarmerAccessPolicy:
    """Admins see every farmer, agents their assigned farmers, farmers only themselves."""

    def can_view(self, actor: Actor, farmer: FarmerRecord) -> bool:
        """Return True if the actor may see this farmer."""
        if actor.role == Role.ADMIN:
            return True
        if actor.role == Role.AGENT:
            return farmer.agent_id == actor.id
        return farmer.id == actor.id
