import asyncio
from uuid import uuid4

import httpx
import pytest
from app.clients.ai_client import AiClient
from app.container import GatewayContainer
from app.core.concurrency_limiter import ConcurrencyLimiter
from app.core.token_codec import TokenCodec
from app.main import create_app
from app.services.auth_service import AuthService
from app.services.chat_service import ChatService
from fastapi.testclient import TestClient
from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.errors import CapacityError
from khetsetu_shared.headers import ACTOR_ID_HEADER, ACTOR_ROLE_HEADER
from khetsetu_shared.service_http import ServiceHttp

from tests.conftest import build_settings

AGENT = Actor(id=uuid4(), role=Role.AGENT)
REPLY = {"thread_id": str(uuid4()), "outcome": "QUESTION", "message": "Please tell me the amount."}


def build_client(handler, limit=5) -> tuple[TestClient, TokenCodec]:
    codec = TokenCodec("s" * 32, 3600)
    ai_http = httpx.AsyncClient(base_url="http://ai.test", transport=httpx.MockTransport(handler))
    chat = ChatService(
        AiClient(ServiceHttp(ai_http, "key", "AI orchestrator")), ConcurrencyLimiter(limit, 0.05)
    )
    unused = object()
    container = GatewayContainer(
        token_codec=codec,
        auth=AuthService(unused, codec),
        agents=unused,
        farmers=unused,
        fields=unused,
        cycles=unused,
        expenses=unused,
        crops=unused,
        seasons=unused,
        incomes=unused,
        reports=unused,
        chat=chat,
        schemes=chat,
        notifications=chat,
        scheme_proposals=chat,
    )
    return TestClient(create_app(build_settings(), container), raise_server_exceptions=False), codec


def auth(codec: TokenCodec, actor: Actor = AGENT) -> dict[str, str]:
    return {"Authorization": f"Bearer {codec.issue(actor)}"}


def test_message_goes_to_the_orchestrator_as_the_verified_person():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["actor"] = request.headers[ACTOR_ID_HEADER], request.headers[ACTOR_ROLE_HEADER]
        return httpx.Response(200, json=REPLY)

    client, codec = build_client(handler)
    response = client.post("/api/v1/chat", json={"message": "hello"}, headers=auth(codec))
    assert response.status_code == 200
    assert response.json() == REPLY
    assert seen == {"path": "/internal/v1/chat", "actor": (str(AGENT.id), "AGENT")}


def test_chat_needs_a_login():
    client, _ = build_client(lambda _: httpx.Response(200, json=REPLY))
    assert client.post("/api/v1/chat", json={"message": "hello"}).status_code == 401


@pytest.mark.parametrize("message", ["", "x" * 1001])
def test_message_length_is_limited_before_it_reaches_the_model(message):
    client, codec = build_client(lambda _: httpx.Response(200, json=REPLY))
    response = client.post("/api/v1/chat", json={"message": message}, headers=auth(codec))
    assert response.status_code == 422


def test_confirm_is_passed_on():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        return httpx.Response(200, json={**REPLY, "outcome": "SAVED"})

    client, codec = build_client(handler)
    body = {"thread_id": REPLY["thread_id"], "confirmed": True}
    assert (
        client.post("/api/v1/chat/confirm", json=body, headers=auth(codec)).json()["outcome"]
        == "SAVED"
    )
    assert seen["path"] == "/internal/v1/chat/confirm"


def test_model_failure_reaches_the_user_as_a_retry_message():
    error = {"error": {"code": "LLM_ERROR", "message": "x", "request_id": "r"}}
    client, codec = build_client(lambda _: httpx.Response(502, json=error))
    response = client.post("/api/v1/chat", json={"message": "hello"}, headers=auth(codec))
    assert response.status_code == 502
    assert response.json()["error"]["message"] == "Something went wrong. Please try again."


def test_unreachable_orchestrator_is_a_bad_gateway():
    def refuse(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    client, codec = build_client(refuse)
    assert (
        client.post("/api/v1/chat", json={"message": "hello"}, headers=auth(codec)).status_code
        == 502
    )


async def test_limiter_turns_away_callers_beyond_the_cap_and_frees_slots():
    limiter = ConcurrencyLimiter(1, 0.05)
    release = asyncio.Event()

    async def hold() -> None:
        async with limiter.slot():
            await release.wait()

    holder = asyncio.create_task(hold())
    await asyncio.sleep(0.01)
    with pytest.raises(CapacityError):
        async with limiter.slot():
            pass
    release.set()
    await holder
    async with limiter.slot():
        pass


WAV_BODY = {"audio": {"data": "UklGRmZha2U=", "mime_type": "audio/wav"}}
VOICE_REPLY = {
    "transcript": "Which crop should I sow?",
    "reply": REPLY,
    "speech": {"data": "UklGRnNwZWVjaA==", "mime_type": "audio/wav"},
}


def test_a_recording_goes_to_the_orchestrator_as_the_verified_person():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["actor"] = request.headers[ACTOR_ID_HEADER]
        return httpx.Response(200, json=VOICE_REPLY)

    client, codec = build_client(handler)
    response = client.post("/api/v1/chat/voice", json=WAV_BODY, headers=auth(codec))
    assert response.status_code == 200
    assert response.json() == VOICE_REPLY
    assert seen == {"path": "/internal/v1/chat/voice", "actor": str(AGENT.id)}


def test_a_recording_needs_a_login():
    client, _ = build_client(lambda _: httpx.Response(200, json=VOICE_REPLY))
    assert client.post("/api/v1/chat/voice", json=WAV_BODY).status_code == 401


@pytest.mark.parametrize(
    "audio",
    [
        {"data": "UklGRmZha2U=", "mime_type": "audio/mpeg"},
        {"data": "not base64!!", "mime_type": "audio/wav"},
        {"data": "A" * 900_004, "mime_type": "audio/wav"},
    ],
)
def test_a_recording_that_is_not_a_short_wav_is_refused_before_the_model(audio):
    calls = []
    client, codec = build_client(lambda request: calls.append(request))
    response = client.post("/api/v1/chat/voice", json={"audio": audio}, headers=auth(codec))
    assert response.status_code == 422
    assert calls == []
