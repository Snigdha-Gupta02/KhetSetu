import httpx
from app.clients.api_client import ApiClient
from app.clients.farm_api import FarmApi
from app.controllers.admin_controller import AdminController
from app.controllers.agent_controller import AgentController
from app.controllers.outcome import CONFIRMATION_CODE, INVALID_INPUT_MESSAGE
from app.core.session_manager import SessionManager
from khetsetu_shared.contracts.auth import TokenResponse
from khetsetu_shared.contracts.common import Role

FARMER_ID = "6f1c1e2e-1c1c-4c1c-8c1c-1c1c1c1c1c1c"
EXPENSE = {
    "category": "SEED",
    "item": "Wheat seed",
    "amount": "500",
    "date": "2026-01-10",
}


def build(handler):
    api = ApiClient(httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler)))
    session = SessionManager({})
    session.store_login(
        TokenResponse(access_token="tok", token_type="bearer", expires_in=60, role=Role.AGENT)
    )
    return FarmApi(api), session


def error_body(code, message):
    return {"error": {"code": code, "message": message}}


def test_confirmation_error_becomes_a_warning():
    farm_api, session = build(
        lambda _: httpx.Response(409, json=error_body(CONFIRMATION_CODE, "Possible duplicate"))
    )
    outcome = AgentController(farm_api, session).create_expense(FARMER_ID, EXPENSE)
    assert (outcome.warning, outcome.error, outcome.is_saved) == ("Possible duplicate", None, False)


def test_other_errors_are_shown_as_errors():
    farm_api, session = build(lambda _: httpx.Response(403, json=error_body("FORBIDDEN", "No")))
    outcome = AgentController(farm_api, session).create_expense(FARMER_ID, EXPENSE)
    assert (outcome.error, outcome.warning) == ("No", None)


def test_invalid_input_never_reaches_the_gateway():
    calls = []
    farm_api, session = build(lambda request: calls.append(request))
    outcome = AgentController(farm_api, session).create_expense(FARMER_ID, {"item": ""})
    assert outcome.error.startswith(INVALID_INPUT_MESSAGE)
    assert calls == []


def test_void_sends_reason_and_token_and_accepts_no_content():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["auth"] = request.headers["Authorization"]
        seen["body"] = request.read()
        return httpx.Response(204)

    farm_api, session = build(handler)
    outcome = AgentController(farm_api, session).void_field(FARMER_ID, "Entered by mistake")
    assert outcome.is_saved
    assert seen["path"] == f"/api/v1/fields/{FARMER_ID}/void"
    assert seen["auth"] == "Bearer tok"
    assert b"Entered by mistake" in seen["body"]


def test_lists_ask_for_a_page_and_parse_it():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["query"] = dict(request.url.params)
        return httpx.Response(200, json={"items": [], "total": 0, "limit": 100, "offset": 0})

    farm_api, session = build(handler)
    page = AdminController(farm_api, session).list_crops()
    assert page.total == 0
    assert seen["query"] == {"limit": "100"}


def test_agent_creation_validates_before_sending():
    farm_api, session = build(lambda _: httpx.Response(500))
    outcome = AdminController(farm_api, session).create_agent({"username": "x", "password": "y"})
    assert outcome.error.startswith(INVALID_INPUT_MESSAGE)
    assert "username" in outcome.error and "password" in outcome.error
