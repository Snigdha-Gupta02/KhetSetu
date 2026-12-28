from uuid import uuid4

import pytest
from app.main import create_app
from fastapi.testclient import TestClient
from khetsetu_shared.headers import ACTOR_ID_HEADER, ACTOR_ROLE_HEADER, INTERNAL_KEY_HEADER
from khetsetu_shared.testing import FARMER_BODY

from tests.conftest import build_settings, build_test_container
from tests.fakes import FakeStore

INTERNAL = {INTERNAL_KEY_HEADER: "test-key"}
ADMIN_HEADERS = {**INTERNAL, ACTOR_ID_HEADER: str(uuid4()), ACTOR_ROLE_HEADER: "ADMIN"}
AGENT_HEADERS = {**INTERNAL, ACTOR_ID_HEADER: str(uuid4()), ACTOR_ROLE_HEADER: "AGENT"}


@pytest.fixture
def client():
    container = build_test_container(FakeStore())
    return TestClient(create_app(build_settings(), container), raise_server_exceptions=False)


def test_missing_internal_key_is_rejected_with_standard_body(client):
    response = client.get("/internal/v1/agents")
    assert response.status_code == 401
    assert set(response.json()["error"]) == {"code", "message", "request_id"}


def test_missing_actor_is_rejected(client):
    assert client.get("/internal/v1/agents", headers=INTERNAL).status_code == 401


def test_admin_creates_agent_and_agent_can_log_in(client):
    created = client.post(
        "/internal/v1/agents",
        json={"username": "agent1", "password": "longpass1"},
        headers=ADMIN_HEADERS,
    )
    assert created.status_code == 201
    assert "password" not in created.text
    login = client.post(
        "/internal/v1/auth/staff",
        json={"username": "agent1", "password": "longpass1"},
        headers=INTERNAL,
    )
    assert login.status_code == 200
    assert login.json() == {"id": created.json()["id"], "role": "AGENT", "source": "FORM"}


def test_agent_cannot_create_agents(client):
    response = client.post(
        "/internal/v1/agents",
        json={"username": "agent2", "password": "longpass1"},
        headers=AGENT_HEADERS,
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "PERMISSION_DENIED"


def test_bad_login_is_401_and_invalid_body_is_422(client):
    bad = client.post(
        "/internal/v1/auth/staff", json={"username": "x", "password": "y"}, headers=INTERNAL
    )
    assert bad.status_code == 401
    invalid = client.post(
        "/internal/v1/auth/farmer", json={"phone": "1", "pin": "a"}, headers=INTERNAL
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"


def test_farmer_flow_with_access_rules(client):
    created = client.post("/internal/v1/farmers", json=FARMER_BODY, headers=AGENT_HEADERS)
    assert created.status_code == 201
    assert "pin" not in created.text
    farmer_id = created.json()["id"]
    other_agent = {**INTERNAL, ACTOR_ID_HEADER: str(uuid4()), ACTOR_ROLE_HEADER: "AGENT"}
    own = client.get(f"/internal/v1/farmers/{farmer_id}", headers=AGENT_HEADERS)
    assert own.status_code == 200
    assert client.get(f"/internal/v1/farmers/{farmer_id}", headers=other_agent).status_code == 404
    farmer_headers = {**INTERNAL, ACTOR_ID_HEADER: farmer_id, ACTOR_ROLE_HEADER: "FARMER"}
    assert (
        client.get(f"/internal/v1/farmers/{farmer_id}", headers=farmer_headers).status_code == 200
    )
    assert client.get("/internal/v1/farmers", headers=farmer_headers).status_code == 403
    login = client.post(
        "/internal/v1/auth/farmer", json={"phone": "9876543210", "pin": "1234"}, headers=INTERNAL
    )
    assert login.json() == {"id": farmer_id, "role": "FARMER", "source": "FORM"}


def test_invalid_farmer_body_and_agent_cannot_assign(client):
    bad = client.post(
        "/internal/v1/farmers", json={**FARMER_BODY, "state": "Atlantis"}, headers=AGENT_HEADERS
    )
    assert bad.status_code == 422
    response = client.put(
        f"/internal/v1/farmers/{uuid4()}/agent",
        json={"agent_id": str(uuid4())},
        headers=AGENT_HEADERS,
    )
    assert response.status_code == 403
