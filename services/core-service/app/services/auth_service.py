"""Verifies logins for staff and farmers."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.errors import AccountLockedError, AuthenticationError

from app.core.hasher import PasswordHasher
from app.domain.login import LoginState
from app.repositories.ports import LoginStore
from app.repositories.unit_of_work import UnitOfWork
from app.services.lockout_policy import LockoutPolicy

logger = logging.getLogger(__name__)

INVALID_CREDENTIALS = "Invalid credentials"
UNKNOWN_ACCOUNT_SECRET = "unknown-account"  # noqa: S105

StoreSelector = Callable[[UnitOfWork], LoginStore]


def utc_now() -> datetime:
    """Return the current time with a timezone."""
    return datetime.now(UTC)


def select_staff_store(unit_of_work: UnitOfWork) -> LoginStore:
    """Pick the table of admins and field agents."""
    return unit_of_work.users


def select_farmer_store(unit_of_work: UnitOfWork) -> LoginStore:
    """Pick the table of farmers."""
    return unit_of_work.farmers


class AuthService:
    """Checks credentials and keeps the failed-login counters."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        hasher: PasswordHasher,
        lockout_policy: LockoutPolicy,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._hasher = hasher
        self._lockout_policy = lockout_policy
        self._clock = clock
        self._decoy_hash = hasher.hash_secret(UNKNOWN_ACCOUNT_SECRET)

    async def authenticate_staff(self, username: str, password: str) -> Actor:
        """Verify an admin or field agent.

        Raises:
            AuthenticationError: If the credentials are wrong.
            AccountLockedError: If the account is temporarily locked.

        """
        return await self._authenticate(select_staff_store, username, password)

    async def authenticate_farmer(self, phone: str, pin: str) -> Actor:
        """Verify a farmer by phone number and PIN.

        Raises:
            AuthenticationError: If the credentials are wrong.
            AccountLockedError: If the account is temporarily locked.

        """
        return await self._authenticate(select_farmer_store, phone, pin)

    async def _authenticate(
        self, select_store: StoreSelector, identifier: str, secret: str
    ) -> Actor:
        async with self._unit_of_work_factory() as unit_of_work:
            record = await select_store(unit_of_work).find_login_record(identifier)
        if record is None:
            await self._hasher.verify_secret_async(secret, self._decoy_hash)
            raise AuthenticationError(INVALID_CREDENTIALS)
        if self._lockout_policy.is_locked(record.state, self._clock()):
            raise AccountLockedError("Too many failed attempts. Try again later.")
        if not await self._hasher.verify_secret_async(secret, record.secret_hash):
            await self._record(select_store, record.subject_id, self._after_failure)
            logger.info("Login failed for account %s", record.subject_id)
            raise AuthenticationError(INVALID_CREDENTIALS)
        await self._record(select_store, record.subject_id, self._after_success)
        logger.info("Login succeeded for account %s", record.subject_id)
        return Actor(id=record.subject_id, role=record.role)

    def _after_failure(self, state: LoginState) -> LoginState:
        return self._lockout_policy.after_failure(state, self._clock())

    def _after_success(self, _state: LoginState) -> LoginState:
        return self._lockout_policy.after_success()

    async def _record(
        self,
        select_store: StoreSelector,
        subject_id: UUID,
        next_state: Callable[[LoginState], LoginState],
    ) -> None:
        async with self._unit_of_work_factory() as unit_of_work:
            store = select_store(unit_of_work)
            state = await store.lock_login_state(subject_id)
            await store.update_login_state(subject_id, next_state(state))
