from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.container import GatewayContainer
from app.core.token_codec import TokenCodec
from app.main import create_app
from app.services.auth_service import AuthService
from fastapi.testclient import TestClient
from khetsetu_shared.contracts.common import Actor, Page, Role
from khetsetu_shared.contracts.people import AgentRead, FarmerRead
from khetsetu_shared.errors import AuthenticationError, NotFoundError
from khetsetu_shared.testing import FARMER_BODY

from tests.conftest import build_settings

ADMIN = Actor(id=uuid4(), role=Role.ADMIN)
AGENT = Actor(id=uuid4(), role=Role.AGENT)
FARMER = Actor(id=uuid4(), role=Role.FARMER)


def now() -> datetime:
    return datetime.now(UTC)


class FakeCoreClient:
    def __init__(self) -> None:
        self.calls = []

    async def verify_staff(self, request):
        if request.password != "right-pass":
            raise AuthenticationError("Invalid credentials")
        return AGENT

    async def verify_farmer(self, request):
        return FARMER

    async def create_agent(self, actor, new_agent):
        self.calls.append(("create_agent", actor))
        return AgentRead(id=uuid4(), username=new_agent.username, role=Role.AGENT, created_at=now())

    async def list_agents(self, actor, page):
        return Page[AgentRead](items=[], total=0, limit=page.limit, offset=page.offset)

    async def create_farmer(self, actor, profile):
        self.calls.append(("create_farmer", actor))
        return FarmerRead(
            id=uuid4(), agent_id=actor.id, created_at=now(), **profile.model_dump(exclude={"pin"})
        )

    async def list_farmers(self, actor, page):
        return Page[FarmerRead](items=[], total=0, limit=page.limit, offset=page.offset)

    async def get_farmer(self, actor, farmer_id):
        raise NotFoundError("Farmer not found")

    async def assign_agent(self, actor, farmer_id, assignment):
        raise NotFoundError("Farmer not found")


@pytest.fixture
def core():
    return FakeCoreClient()


@pytest.fixture
def codec():
    return TokenCodec("s" * 32, 3600)


@pytest.fixture
def client(core, codec):
    container = GatewayContainer(
        token_codec=codec,
        auth=AuthService(core, codec),
        agents=core,
        farmers=core,
        fields=core,
        cycles=core,
        expenses=core,
        crops=core,
        seasons=core,
        incomes=core,
        reports=core,
        chat=core,
        schemes=core,
        notifications=core,
        scheme_proposals=core,
    )
    app = create_app(build_settings(max_page_size=10), container)
    return TestClient(app, raise_server_exceptions=False)


def bearer(codec, actor) -> dict[str, str]:
    return {"Authorization": f"Bearer {codec.issue(actor)}"}


def test_login_returns_token_that_identifies_the_user(client):
    login = client.post("/api/v1/auth/login", json={"username": "a", "password": "right-pass"})
    assert login.status_code == 200
    token = login.json()
    assert token["role"] == "AGENT"
    headers = {"Authorization": f"Bearer {token['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).json() == {
        "id": str(AGENT.id),
        "role": "AGENT",
        "source": "FORM",
    }


def test_farmer_login(client):
    body = {"phone": "9876543210", "pin": "1234"}
    assert client.post("/api/v1/auth/farmer-login", json=body).json()["role"] == "FARMER"


def test_wrong_password_is_401_with_standard_body(client):
    response = client.post("/api/v1/auth/login", json={"username": "a", "password": "bad"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTHENTICATION_FAILED"
    assert response.headers["X-Request-ID"] == response.json()["error"]["request_id"]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer junk"}, {"Authorization": "x"}])
def test_protected_routes_need_a_valid_token(client, headers):
    assert client.get("/api/v1/farmers", headers=headers).status_code == 401


def test_roles_are_enforced(client, codec):
    body = {"username": "agent2", "password": "longpass1"}
    agent, admin, farmer = (bearer(codec, actor) for actor in (AGENT, ADMIN, FARMER))
    assert client.post("/api/v1/agents", json=body, headers=agent).status_code == 403
    assert client.post("/api/v1/agents", json=body, headers=admin).status_code == 201
    assert client.get("/api/v1/farmers", headers=farmer).status_code == 403
    assert client.post("/api/v1/farmers", json=FARMER_BODY, headers=admin).status_code == 403
    assignment = {"agent_id": str(uuid4())}
    put = client.put(f"/api/v1/farmers/{uuid4()}/agent", json=assignment, headers=agent)
    assert put.status_code == 403


def test_agent_creates_farmer_and_secrets_are_not_returned(client, codec, core):
    response = client.post("/api/v1/farmers", json=FARMER_BODY, headers=bearer(codec, AGENT))
    assert response.status_code == 201
    assert "pin" not in response.text
    assert core.calls == [("create_farmer", AGENT)]


def test_input_is_validated_before_reaching_core(client, codec, core):
    bad = {**FARMER_BODY, "phone": "123"}
    response = client.post("/api/v1/farmers", json=bad, headers=bearer(codec, AGENT))
    assert response.status_code == 422
    assert core.calls == []


def test_page_size_is_capped(client, codec):
    admin = bearer(codec, ADMIN)
    assert client.get("/api/v1/farmers?limit=10", headers=admin).status_code == 200
    assert client.get("/api/v1/farmers?limit=11", headers=admin).status_code == 422


def test_core_errors_pass_through_with_their_status(client, codec):
    response = client.get(f"/api/v1/farmers/{uuid4()}", headers=bearer(codec, ADMIN))
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
