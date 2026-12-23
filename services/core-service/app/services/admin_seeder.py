"""Creates the first admin, since only an admin can create other users."""

from __future__ import annotations

import logging
from collections.abc import Callable

from khetsetu_shared.contracts.common import Role

from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import UnitOfWork

logger = logging.getLogger(__name__)


class AdminSeeder:
    """Adds an admin account if the username is not used yet."""

    def __init__(
        self, unit_of_work_factory: Callable[[], UnitOfWork], hasher: PasswordHasher
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._hasher = hasher

    async def seed_admin(self, username: str, password: str) -> bool:
        """Create the admin and return True, or return False if it already exists."""
        password_hash = await self._hasher.hash_secret_async(password)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.users.find_by_username(username) is not None:
                return False
            await unit_of_work.users.add_user(username, password_hash, Role.ADMIN, None)
        logger.info("Admin account created")
        return True
