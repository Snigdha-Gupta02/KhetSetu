import asyncio
from datetime import timedelta

import pytest
from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import DatabaseUnitOfWork
from app.services.admin_seeder import AdminSeeder
from app.services.auth_service import AuthService
from app.services.lockout_policy import LockoutPolicy
from khetsetu_shared.contracts.common import Role
from khetsetu_shared.errors import AuthenticationError


async def test_seeded_admin_can_log_in_and_failures_are_stored(database):
    hasher = PasswordHasher()

    def factory():
        return DatabaseUnitOfWork(database)

    assert await AdminSeeder(factory, hasher).seed_admin("boss", "longpass1") is True
    assert await AdminSeeder(factory, hasher).seed_admin("boss", "longpass1") is False
    auth = AuthService(factory, hasher, LockoutPolicy(3, timedelta(minutes=5)))
    with pytest.raises(AuthenticationError):
        await auth.authenticate_staff("boss", "wrong")
    async with factory() as uow:
        assert (await uow.users.find_login_record("boss")).state.failed_login_count == 1
    assert (await auth.authenticate_staff("boss", "longpass1")).role == Role.ADMIN


async def test_simultaneous_wrong_guesses_are_all_counted(database):
    hasher = PasswordHasher()

    def factory():
        return DatabaseUnitOfWork(database)

    await AdminSeeder(factory, hasher).seed_admin("boss", "longpass1")
    auth = AuthService(factory, hasher, LockoutPolicy(10, timedelta(minutes=5)))

    async def wrong_guess() -> None:
        with pytest.raises(AuthenticationError):
            await auth.authenticate_staff("boss", "wrong")

    await asyncio.gather(*(wrong_guess() for _ in range(5)))
    async with factory() as uow:
        assert (await uow.users.find_login_record("boss")).state.failed_login_count == 5
