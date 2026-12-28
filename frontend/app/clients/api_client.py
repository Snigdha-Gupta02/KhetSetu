"""The only place that talks to the gateway."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx
from khetsetu_shared.contracts.auth import FarmerLoginRequest, StaffLoginRequest, TokenResponse
from khetsetu_shared.contracts.common import Actor

HTTP_ERROR_THRESHOLD = 400
NO_CONTENT = 204
UNREACHABLE_MESSAGE = "Cannot reach the server. Please try again."
UNEXPECTED_MESSAGE = "Something went wrong. Please try again."


class ApiError(Exception):
    """A failed gateway call, with a message that is safe to show to the user."""

    def __init__(self, message: str, code: str | None = None) -> None:
        """Keep the user-facing message and the error code, if the gateway sent one."""
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass(frozen=True)
class _Call:
    method: str
    path: str
    body: dict | None
    params: dict | None
    access_token: str | None


class ApiClient:
    """Wraps gateway calls and turns failures into ``ApiError``."""

    def __init__(self, http_client: httpx.Client) -> None:
        """Use an HTTP client whose base URL is the gateway."""
        self._http_client = http_client

    def login_staff(self, username: str, password: str) -> TokenResponse:
        """Log in an admin or field agent."""
        body = StaffLoginRequest(username=username, password=password)
        return TokenResponse.model_validate(self.post("/api/v1/auth/login", body=body.model_dump()))

    def login_farmer(self, phone: str, pin: str) -> TokenResponse:
        """Log in a farmer."""
        body = FarmerLoginRequest(phone=phone, pin=pin)
        payload = self.post("/api/v1/auth/farmer-login", body=body.model_dump())
        return TokenResponse.model_validate(payload)

    def fetch_current_actor(self, access_token: str) -> Actor:
        """Return the person the token belongs to."""
        return Actor.model_validate(self.get("/api/v1/auth/me", access_token=access_token))

    def get(self, path: str, *, params: dict | None = None, access_token: str | None = None) -> Any:
        """Read from the gateway and return the decoded body, or None when there is none."""
        return self._send(_Call("GET", path, None, params, access_token))

    def post(self, path: str, *, body: dict | None = None, access_token: str | None = None) -> Any:
        """Send data to the gateway and return the decoded body, or None when there is none."""
        return self._send(_Call("POST", path, body, None, access_token))

    def put(self, path: str, *, body: dict | None = None, access_token: str | None = None) -> Any:
        """Replace data in the gateway and return the decoded body, or None when there is none."""
        return self._send(_Call("PUT", path, body, None, access_token))

    def _send(self, call: _Call) -> Any:
        token = call.access_token
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http_client.request(
                call.method, call.path, json=call.body, params=call.params, headers=headers
            )
        except httpx.HTTPError as error:
            raise ApiError(UNREACHABLE_MESSAGE) from error
        if response.status_code >= HTTP_ERROR_THRESHOLD:
            raise self._read_error(response)
        return None if response.status_code == NO_CONTENT else response.json()

    @staticmethod
    def _read_error(response: httpx.Response) -> ApiError:
        try:
            error = response.json()["error"]
            return ApiError(error["message"], error.get("code"))
        except (ValueError, KeyError, TypeError):
            return ApiError(UNEXPECTED_MESSAGE)
