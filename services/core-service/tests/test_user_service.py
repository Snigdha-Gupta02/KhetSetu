from uuid import uuid4

import pytest
from app.core.hasher import PasswordHasher
from app.services.user_service import UserService
from khetsetu_shared.contracts.common import Actor, PageRequest, Role
from khetsetu_shared.contracts.people import AgentCreate
from khetsetu_shared.errors import ConflictError, PermissionDeniedError, ValidationAppError

from tests.fakes import FakeStore

MAX_PAGE = 5
ADMIN = Actor(id=uuid4(), role=Role.ADMIN)
AGENT = Actor(id=uuid4(), role=Role.AGENT)


@pytest.fixture
def store():
    return FakeStore()


@pytest.fixture
def service(store):
    return UserService(store.unit_of_work, PasswordHasher(), MAX_PAGE)


async def test_admin_creates_agent_with_hashed_password(service, store):
    created = await service.create_agent(
        ADMIN, AgentCreate(username="agent1", password="longpass1")
    )
    stored = store.users[created.id]
    assert created.role == Role.AGENT
    assert stored.password_hash != "longpass1"
    assert stored.created_by == ADMIN.id


async def test_duplicate_username_is_a_conflict(service):
    body = AgentCreate(username="agent1", password="longpass1")
    await service.create_agent(ADMIN, body)
    with pytest.raises(ConflictError):
        await service.create_agent(ADMIN, body)


@pytest.mark.parametrize("actor", [AGENT, Actor(id=uuid4(), role=Role.FARMER)])
async def test_only_admin_may_create_or_list(service, actor):
    with pytest.raises(PermissionDeniedError):
        await service.create_agent(actor, AgentCreate(username="x" * 3, password="longpass1"))
    with pytest.raises(PermissionDeniedError):
        await service.list_agents(actor, PageRequest())


async def test_list_agents_is_paged_and_capped(service):
    for index in range(3):
        await service.create_agent(
            ADMIN, AgentCreate(username=f"agent{index}", password="longpass1")
        )
    page = await service.list_agents(ADMIN, PageRequest(limit=2, offset=0))
    assert (len(page.items), page.total) == (2, 3)
    with pytest.raises(ValidationAppError):
        await service.list_agents(ADMIN, PageRequest(limit=MAX_PAGE + 1))
