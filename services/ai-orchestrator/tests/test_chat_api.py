import pytest
from app.main import create_app
from fastapi.testclient import TestClient
from khetsetu_shared.errors import LlmError
from khetsetu_shared.headers import ACTOR_ID_HEADER, ACTOR_ROLE_HEADER, INTERNAL_KEY_HEADER

from tests.conftest import build_settings, make_flow
from tests.fakes import AGENT, FakeTools, ScriptedLlm, farmer, field

HEADERS = {
    INTERNAL_KEY_HEADER: "test-key",
    ACTOR_ID_HEADER: str(AGENT.id),
    ACTOR_ROLE_HEADER: "AGENT",
}


@pytest.fixture
def client():
    llm = ScriptedLlm(IntentResult=[{"intent": "OTHER"}, LlmError("down")])
    flow = make_flow(llm, FakeTools([farmer("Ramesh")], [field("North Field")]))
    app = create_app(build_settings(), flow.container)
    return TestClient(app, raise_server_exceptions=False)


def test_internal_key_is_required(client):
    response = client.post("/internal/v1/chat", json={"message": "hi"})
    assert response.status_code == 401


def test_caller_identity_is_required(client):
    response = client.post(
        "/internal/v1/chat", json={"message": "hi"}, headers={INTERNAL_KEY_HEADER: "test-key"}
    )
    assert response.status_code == 401


def test_message_is_answered(client):
    response = client.post("/internal/v1/chat", json={"message": "hi"}, headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["outcome"] == "REFUSED"


def test_model_failure_is_a_retry_message_with_no_details(client):
    client.post("/internal/v1/chat", json={"message": "hi"}, headers=HEADERS)
    response = client.post("/internal/v1/chat", json={"message": "hi"}, headers=HEADERS)
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "LLM_ERROR"
    assert "down" not in response.text


def test_empty_message_is_rejected(client):
    assert (
        client.post("/internal/v1/chat", json={"message": ""}, headers=HEADERS).status_code == 422
    )


def test_confirming_nothing_is_not_found(client):
    body = {"thread_id": "6f1c1e2e-1c1c-4c1c-8c1c-1c1c1c1c1c1c", "confirmed": True}
    assert client.post("/internal/v1/chat/confirm", json=body, headers=HEADERS).status_code == 404
