from http import HTTPStatus

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from khetsetu_shared import errors
from khetsetu_shared.error_responses import register_exception_handlers, status_for
from khetsetu_shared.middleware import RequestIdMiddleware
from khetsetu_shared.request_context import REQUEST_ID_HEADER, accept_request_id


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (errors.NotFoundError("x"), HTTPStatus.NOT_FOUND),
        (errors.ConflictError("x"), HTTPStatus.CONFLICT),
        (errors.ConfirmationRequiredError("x"), HTTPStatus.CONFLICT),
        (errors.AuthenticationError("x"), HTTPStatus.UNAUTHORIZED),
        (errors.AccountLockedError("x"), HTTPStatus.LOCKED),
        (errors.PermissionDeniedError("x"), HTTPStatus.FORBIDDEN),
        (errors.RateLimitError("x"), HTTPStatus.TOO_MANY_REQUESTS),
        (errors.CapacityError("x"), HTTPStatus.SERVICE_UNAVAILABLE),
        (errors.DatabaseError("x"), HTTPStatus.INTERNAL_SERVER_ERROR),
        (errors.UpstreamServiceError("x"), HTTPStatus.BAD_GATEWAY),
        (errors.LlmError("x"), HTTPStatus.BAD_GATEWAY),
        (errors.AssistantUnavailableError("x"), HTTPStatus.SERVICE_UNAVAILABLE),
    ],
)
def test_status_mapping(error, status):
    assert status_for(error) == status


def test_error_from_code_round_trip():
    rebuilt = errors.error_from_code("NOT_FOUND", "gone")
    assert isinstance(rebuilt, errors.NotFoundError)
    assert rebuilt.message == "gone"


def test_error_from_unknown_code_is_upstream_error():
    assert isinstance(errors.error_from_code("NOPE", "x"), errors.UpstreamServiceError)


def test_assistant_unavailable_shows_its_message_and_survives_the_round_trip():
    error = errors.AssistantUnavailableError("Not set up yet")
    assert error.public_message == "Not set up yet"
    rebuilt = errors.error_from_code(error.code, error.public_message)
    assert isinstance(rebuilt, errors.AssistantUnavailableError)


def test_internal_errors_hide_their_message():
    assert "secret" not in errors.DatabaseError("secret detail").public_message


def _build_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)
    app.add_middleware(RequestIdMiddleware)

    @app.get("/missing")
    async def missing() -> None:
        raise errors.NotFoundError("Farmer not found")

    @app.get("/boom")
    async def boom() -> None:
        raise RuntimeError("password=hunter2")

    @app.get("/number/{value}")
    async def number(value: int) -> int:
        return value

    return app


def test_handler_returns_standard_body_with_request_id():
    client = TestClient(_build_app(), raise_server_exceptions=False)
    response = client.get("/missing", headers={REQUEST_ID_HEADER: "abcdef123456"})
    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {
        "error": {"code": "NOT_FOUND", "message": "Farmer not found", "request_id": "abcdef123456"}
    }
    assert response.headers[REQUEST_ID_HEADER] == "abcdef123456"


def test_unexpected_error_leaks_nothing():
    client = TestClient(_build_app(), raise_server_exceptions=False)
    response = client.get("/boom")
    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert "hunter2" not in response.text


def test_validation_error_uses_standard_body():
    client = TestClient(_build_app(), raise_server_exceptions=False)
    response = client.get("/number/abc")
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_unsafe_request_id_is_replaced():
    assert accept_request_id("bad id!\n") != "bad id!\n"
    assert accept_request_id(None)
