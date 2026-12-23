from uuid import uuid4

import pytest
from app.core.hasher import PasswordHasher
from app.services.farmer_access import FarmerAccessPolicy
from app.services.farmer_service import FarmerService
from khetsetu_shared.contracts.common import Actor, PageRequest, Role
from khetsetu_shared.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)

from tests.fakes import FakeStore
from tests.farmer_data import PROFILE

ADMIN = Actor(id=uuid4(), role=Role.ADMIN)
AGENT_A = Actor(id=uuid4(), role=Role.AGENT)
AGENT_B = Actor(id=uuid4(), role=Role.AGENT)


@pytest.fixture
def store():
    return FakeStore()


@pytest.fixture
def service(store):
    return FarmerService(store.unit_of_work, PasswordHasher(), FarmerAccessPolicy(), 50)


async def test_agent_creates_farmer_assigned_to_self_with_hashed_pin(service, store):
    farmer = await service.create_farmer(AGENT_A, PROFILE)
    stored = store.farmers[farmer.id]
    assert farmer.agent_id == AGENT_A.id
    assert stored.pin_hash != PROFILE.pin
    assert not hasattr(farmer, "pin_hash")


async def test_duplicate_phone_is_a_conflict(service):
    await service.create_farmer(AGENT_A, PROFILE)
    with pytest.raises(ConflictError):
        await service.create_farmer(AGENT_B, PROFILE)


@pytest.mark.parametrize("actor", [ADMIN, Actor(id=uuid4(), role=Role.FARMER)])
async def test_only_agents_create_farmers(service, actor):
    with pytest.raises(PermissionDeniedError):
        await service.create_farmer(actor, PROFILE)


async def test_agent_sees_only_assigned_farmers(service):
    mine = await service.create_farmer(AGENT_A, PROFILE)
    other = await service.create_farmer(AGENT_B, PROFILE.model_copy(update={"phone": "9000000001"}))
    assert [f.id for f in (await service.list_farmers(AGENT_A, PageRequest())).items] == [mine.id]
    assert (await service.list_farmers(ADMIN, PageRequest())).total == 2
    assert (await service.get_farmer(AGENT_A, mine.id)).id == mine.id
    with pytest.raises(NotFoundError):
        await service.get_farmer(AGENT_A, other.id)


async def test_farmer_reads_only_self_and_cannot_list(service):
    first = await service.create_farmer(AGENT_A, PROFILE)
    second = await service.create_farmer(
        AGENT_A, PROFILE.model_copy(update={"phone": "9000000001"})
    )
    farmer_actor = Actor(id=first.id, role=Role.FARMER)
    assert (await service.get_farmer(farmer_actor, first.id)).id == first.id
    with pytest.raises(NotFoundError):
        await service.get_farmer(farmer_actor, second.id)
    with pytest.raises(PermissionDeniedError):
        await service.list_farmers(farmer_actor, PageRequest())


async def test_list_page_limit_is_enforced(service):
    with pytest.raises(ValidationAppError):
        await service.list_farmers(ADMIN, PageRequest(limit=51))


async def test_admin_reassigns_to_an_agent_only(service, store):
    async with store.unit_of_work() as uow:
        target = await uow.users.add_user("agent2", "h", Role.AGENT, None)
        admin_user = await uow.users.add_user("boss", "h", Role.ADMIN, None)
    farmer = await service.create_farmer(AGENT_A, PROFILE)
    assert (await service.assign_agent(ADMIN, farmer.id, target.id)).agent_id == target.id
    with pytest.raises(NotFoundError):
        await service.assign_agent(ADMIN, farmer.id, admin_user.id)
    with pytest.raises(NotFoundError):
        await service.assign_agent(ADMIN, uuid4(), target.id)
    with pytest.raises(PermissionDeniedError):
        await service.assign_agent(AGENT_A, farmer.id, target.id)
