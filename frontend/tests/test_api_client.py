import httpx
import pytest
from app.clients.api_client import UNEXPECTED_MESSAGE, UNREACHABLE_MESSAGE, ApiClient, ApiError

TOKEN = {"access_token": "abc", "token_type": "bearer", "expires_in": 60, "role": "AGENT"}


def build_client(handler) -> ApiClient:
    http_client = httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler))
    return ApiClient(http_client)


def test_staff_login_returns_token():
    login = build_client(lambda _: httpx.Response(200, json=TOKEN)).login_staff("a", "b")
    assert (login.access_token, login.role.value) == ("abc", "AGENT")


def test_farmer_login_posts_to_farmer_route():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        return httpx.Response(200, json={**TOKEN, "role": "FARMER"})

    build_client(handler).login_farmer("9876543210", "1234")
    assert seen["path"] == "/api/v1/auth/farmer-login"


def test_error_message_from_gateway_is_shown():
    body = {"error": {"code": "AUTHENTICATION_FAILED", "message": "Invalid credentials"}}
    client = build_client(lambda _: httpx.Response(401, json=body))
    with pytest.raises(ApiError, match="Invalid credentials"):
        client.login_staff("a", "b")


def test_unreachable_gateway_gives_friendly_message():
    def refuse(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(ApiError) as error:
        build_client(refuse).login_staff("a", "b")
    assert error.value.message == UNREACHABLE_MESSAGE


def test_unexpected_error_body_gives_generic_message():
    client = build_client(lambda _: httpx.Response(500, content=b"oops"))
    with pytest.raises(ApiError) as error:
        client.login_staff("a", "b")
    assert error.value.message == UNEXPECTED_MESSAGE


def test_current_actor_sends_bearer_token():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers["Authorization"]
        return httpx.Response(
            200, json={"id": "6f1c1e2e-1c1c-4c1c-8c1c-1c1c1c1c1c1c", "role": "ADMIN"}
        )

    actor = build_client(handler).fetch_current_actor("tok")
    assert seen["auth"] == "Bearer tok"
    assert actor.role.value == "ADMIN"
