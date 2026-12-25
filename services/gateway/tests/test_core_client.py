import json
from uuid import uuid4

import httpx
import pytest
from app.clients.agent_client import AgentClient
from app.clients.auth_client import AuthClient
from app.clients.farmer_client import FarmerClient
from khetsetu_shared.contracts.auth import StaffLoginRequest
from khetsetu_shared.contracts.common import Actor, PageRequest, Role
from khetsetu_shared.errors import AccountLockedError, NotFoundError, UpstreamServiceError
from khetsetu_shared.headers import ACTOR_ID_HEADER, ACTOR_ROLE_HEADER, INTERNAL_KEY_HEADER
from khetsetu_shared.service_http import ServiceHttp

ACTOR = Actor(id=uuid4(), role=Role.ADMIN)
LOGIN = StaffLoginRequest(username="a", password="b")


def build_http(handler) -> ServiceHttp:
    http_client = httpx.AsyncClient(
        base_url="http://core.test", transport=httpx.MockTransport(handler)
    )
    return ServiceHttp(http_client, "internal-key", "Core service")


async def test_sends_internal_key_and_body():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(headers=request.headers, body=json.loads(request.content), url=request.url)
        return httpx.Response(200, json={"id": str(ACTOR.id), "role": "AGENT"})

    actor = await AuthClient(build_http(handler)).verify_staff(LOGIN)
    assert actor.role == Role.AGENT
    assert seen["headers"][INTERNAL_KEY_HEADER] == "internal-key"
    assert seen["body"] == {"username": "a", "password": "b"}
    assert str(seen["url"]).endswith("/internal/v1/auth/staff")


async def test_actor_headers_and_paging_params_are_sent():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(headers=request.headers, params=dict(request.url.params))
        return httpx.Response(200, json={"items": [], "total": 0, "limit": 5, "offset": 10})

    page = await AgentClient(build_http(handler)).list_agents(
        ACTOR, PageRequest(limit=5, offset=10)
    )
    assert page.total == 0
    assert seen["headers"][ACTOR_ID_HEADER] == str(ACTOR.id)
    assert seen["headers"][ACTOR_ROLE_HEADER] == "ADMIN"
    assert seen["params"] == {"limit": "5", "offset": "10"}


def error_response(status: int, code: str, message: str) -> httpx.Response:
    body = {"error": {"code": code, "message": message, "request_id": "x"}}
    return httpx.Response(status, json=body)


async def test_error_body_becomes_matching_domain_error():
    not_found = error_response(404, "NOT_FOUND", "Farmer not found")
    with pytest.raises(NotFoundError, match="Farmer not found"):
        await FarmerClient(build_http(lambda _: not_found)).get_farmer(ACTOR, uuid4())
    locked = error_response(423, "ACCOUNT_LOCKED", "Locked")
    with pytest.raises(AccountLockedError):
        await AuthClient(build_http(lambda _: locked)).verify_staff(LOGIN)


@pytest.mark.parametrize("failure", [httpx.ConnectError("refused"), httpx.ReadTimeout("slow")])
async def test_network_failures_become_upstream_error(failure):
    def fail(_: httpx.Request) -> httpx.Response:
        raise failure

    with pytest.raises(UpstreamServiceError):
        await AgentClient(build_http(fail)).list_agents(ACTOR, PageRequest())


@pytest.mark.parametrize(
    "response",
    [httpx.Response(200, content=b"<html>"), httpx.Response(500, json={"oops": 1})],
)
async def test_unreadable_or_unexpected_reply_becomes_upstream_error(response):
    with pytest.raises(UpstreamServiceError):
        await AgentClient(build_http(lambda _: response)).list_agents(ACTOR, PageRequest())
