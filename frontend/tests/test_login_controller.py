import httpx
import pytest
from app.clients.api_client import ApiClient
from app.controllers.login_controller import INVALID_INPUT_MESSAGE, LoginController
from app.core.session_manager import SessionManager
from khetsetu_shared.contracts.common import Role

TOKEN = {"access_token": "abc", "token_type": "bearer", "expires_in": 60, "role": "AGENT"}


def build_controller(handler):
    storage: dict = {}
    http_client = httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler))
    return LoginController(ApiClient(http_client), SessionManager(storage)), SessionManager(storage)


def test_successful_login_is_stored_in_session():
    controller, session = build_controller(lambda _: httpx.Response(200, json=TOKEN))
    assert controller.log_in_staff("a", "b") is None
    assert session.is_logged_in()
    assert (session.access_token(), session.current_role()) == ("abc", Role.AGENT)


def test_failed_login_returns_message_and_stores_nothing():
    body = {"error": {"code": "AUTHENTICATION_FAILED", "message": "Invalid credentials"}}
    controller, session = build_controller(lambda _: httpx.Response(401, json=body))
    assert controller.log_in_farmer("9876543210", "1234") == "Invalid credentials"
    assert not session.is_logged_in()


def test_logout_clears_session():
    controller, session = build_controller(lambda _: httpx.Response(200, json=TOKEN))
    controller.log_in_staff("a", "b")
    controller.log_out()
    assert not session.is_logged_in()
    assert session.current_role() is None


@pytest.mark.parametrize("pin", ["12", "abcd"])
def test_invalid_input_is_rejected_before_calling_server(pin):
    controller, session = build_controller(lambda _: pytest.fail("server must not be called"))
    assert controller.log_in_farmer("9876543210", pin) == INVALID_INPUT_MESSAGE
    assert not session.is_logged_in()
