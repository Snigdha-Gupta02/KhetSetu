from datetime import timedelta

import pytest
from app.core.hasher import PasswordHasher
from app.services.auth_service import AuthService
from app.services.lockout_policy import LockoutPolicy
from khetsetu_shared.contracts.common import Role
from khetsetu_shared.errors import AccountLockedError, AuthenticationError

from tests.fakes import FakeClock, FakeStore

hasher = PasswordHasher()
MAX_FAILURES = 3


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def store():
    return FakeStore()


@pytest.fixture
def service(store, clock):
    policy = LockoutPolicy(MAX_FAILURES, timedelta(minutes=15))
    return AuthService(store.unit_of_work, hasher, policy, clock)


async def add_staff(store, username="agent1", password="correct-horse", role=Role.AGENT):
    async with store.unit_of_work() as uow:
        return await uow.users.add_user(username, hasher.hash_secret(password), role, None)


async def test_staff_login_returns_actor(service, store):
    user = await add_staff(store)
    actor = await service.authenticate_staff("agent1", "correct-horse")
    assert (actor.id, actor.role) == (user.id, Role.AGENT)


async def test_wrong_password_and_unknown_user_look_the_same(service, store):
    await add_staff(store)
    with pytest.raises(AuthenticationError) as wrong:
        await service.authenticate_staff("agent1", "nope")
    with pytest.raises(AuthenticationError) as unknown:
        await service.authenticate_staff("ghost", "nope")
    assert wrong.value.message == unknown.value.message


async def test_failures_lock_account_even_for_correct_password(service, store):
    await add_staff(store)
    for _ in range(MAX_FAILURES):
        with pytest.raises(AuthenticationError):
            await service.authenticate_staff("agent1", "nope")
    with pytest.raises(AccountLockedError):
        await service.authenticate_staff("agent1", "correct-horse")


async def test_lock_ends_after_duration(service, store, clock):
    await add_staff(store)
    for _ in range(MAX_FAILURES):
        with pytest.raises(AuthenticationError):
            await service.authenticate_staff("agent1", "nope")
    clock.now += timedelta(minutes=16)
    assert (await service.authenticate_staff("agent1", "correct-horse")).role == Role.AGENT


async def test_success_resets_failure_count(service, store):
    user = await add_staff(store)
    with pytest.raises(AuthenticationError):
        await service.authenticate_staff("agent1", "nope")
    await service.authenticate_staff("agent1", "correct-horse")
    assert store.users[user.id].failed_login_count == 0


async def test_farmer_login_uses_phone_and_pin(service, store):
    from tests.farmer_data import PROFILE

    async with store.unit_of_work() as uow:
        farmer = await uow.farmers.add_farmer(PROFILE, hasher.hash_secret("1234"), None, None)
    actor = await service.authenticate_farmer(PROFILE.phone, "1234")
    assert (actor.id, actor.role) == (farmer.id, Role.FARMER)
    with pytest.raises(AuthenticationError):
        await service.authenticate_farmer(PROFILE.phone, "0000")
