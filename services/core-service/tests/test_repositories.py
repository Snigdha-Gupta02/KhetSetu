from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.domain.login import LoginState
from app.repositories.unit_of_work import DatabaseUnitOfWork
from khetsetu_shared.contracts.common import PageRequest, Role
from khetsetu_shared.errors import ConflictError

from tests.farmer_data import PROFILE


async def add_agent(uow, username="agent1"):
    return await uow.users.add_user(username, "hash", Role.AGENT, None)


async def test_user_round_trip_and_unique_username(database):
    async with DatabaseUnitOfWork(database) as uow:
        user = await add_agent(uow)
        assert (await uow.users.find_by_username("agent1")).id == user.id
        assert (await uow.users.find_by_id(user.id)).username == "agent1"
    with pytest.raises(ConflictError):
        async with DatabaseUnitOfWork(database) as uow:
            await add_agent(uow)
            await add_agent(uow)


async def test_voided_user_is_hidden(database):
    async with DatabaseUnitOfWork(database) as uow:
        user = await add_agent(uow)
        user.voided_at = datetime.now(UTC)
        await uow.users.find_by_id(user.id)
    async with DatabaseUnitOfWork(database) as uow:
        assert await uow.users.find_by_username("agent1") is None


async def test_list_agents_pages_and_excludes_admins(database):
    async with DatabaseUnitOfWork(database) as uow:
        for index in range(3):
            await add_agent(uow, f"agent{index}")
        await uow.users.add_user("boss", "hash", Role.ADMIN, None)
        items, total = await uow.users.list_agents(PageRequest(limit=2, offset=0))
        rest, _ = await uow.users.list_agents(PageRequest(limit=2, offset=2))
    assert (len(items), total, len(rest)) == (2, 3, 1)


async def test_login_state_is_stored(database):
    locked_until = datetime(2030, 1, 1, tzinfo=UTC)
    async with DatabaseUnitOfWork(database) as uow:
        user = await add_agent(uow)
        await uow.users.update_login_state(user.id, LoginState(3, locked_until))
    async with DatabaseUnitOfWork(database) as uow:
        record = await uow.users.find_login_record("agent1")
    assert record.state == LoginState(3, locked_until)
    assert record.role == Role.AGENT


async def test_farmer_add_find_and_filter_by_agent(database):
    async with DatabaseUnitOfWork(database) as uow:
        first = await add_agent(uow, "a1")
        second = await add_agent(uow, "a2")
        farmer = await uow.farmers.add_farmer(PROFILE, "pinhash", first.id, first.id)
        assert (await uow.farmers.find_by_phone("9876543210")).id == farmer.id
        own, own_total = await uow.farmers.list_farmers(first.id, PageRequest(limit=10, offset=0))
        other, other_total = await uow.farmers.list_farmers(
            second.id, PageRequest(limit=10, offset=0)
        )
        everyone, _ = await uow.farmers.list_farmers(None, PageRequest(limit=10, offset=0))
    assert (own_total, other_total, len(own), len(other), len(everyone)) == (1, 0, 1, 0, 1)


async def test_farmer_phone_is_unique_and_reassignment_works(database):
    async with DatabaseUnitOfWork(database) as uow:
        first = await add_agent(uow, "a1")
        second = await add_agent(uow, "a2")
        farmer = await uow.farmers.add_farmer(PROFILE, "pinhash", first.id, first.id)
        await uow.farmers.update_agent(farmer.id, second.id)
    async with DatabaseUnitOfWork(database) as uow:
        assert (await uow.farmers.find_by_id(farmer.id)).agent_id == second.id
        assert await uow.farmers.find_by_id(uuid4()) is None
    with pytest.raises(ConflictError):
        async with DatabaseUnitOfWork(database) as uow:
            await uow.farmers.add_farmer(PROFILE, "pinhash", first.id, first.id)
