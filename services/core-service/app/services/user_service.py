"""Business rules for admins and field agents."""

from __future__ import annotations

import logging
from collections.abc import Callable

from khetsetu_shared.contracts.common import Actor, Page, PageRequest, Role
from khetsetu_shared.contracts.people import AgentCreate, AgentRead
from khetsetu_shared.errors import ConflictError

from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role

logger = logging.getLogger(__name__)


class UserService:
    """Creates and lists field agents (ACC-3)."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        hasher: PasswordHasher,
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._hasher = hasher
        self._max_page_size = max_page_size

    async def create_agent(self, actor: Actor, new_agent: AgentCreate) -> AgentRead:
        """Create a field agent; only an admin may do this.

        Raises:
            PermissionDeniedError: If the actor is not an admin.
            ConflictError: If the username is taken.

        """
        require_role(actor, Role.ADMIN)
        password_hash = await self._hasher.hash_secret_async(new_agent.password)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.users.find_by_username(new_agent.username) is not None:
                raise ConflictError("Username is already taken")
            user = await unit_of_work.users.add_user(
                new_agent.username, password_hash, Role.AGENT, actor.id
            )
            created = AgentRead.model_validate(user)
        logger.info("Agent %s created by %s", created.id, actor.id)
        return created

    async def list_agents(self, actor: Actor, page: PageRequest) -> Page[AgentRead]:
        """List field agents; only an admin may do this."""
        require_role(actor, Role.ADMIN)
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            users, total = await unit_of_work.users.list_agents(page.limit, page.offset)
            items = [AgentRead.model_validate(user) for user in users]
        return Page[AgentRead](items=items, total=total, limit=page.limit, offset=page.offset)
