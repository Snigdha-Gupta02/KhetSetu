"""The only place that talks to the gateway."""

from __future__ import annotations

import httpx
from khetsetu_shared.contracts.auth import FarmerLoginRequest, StaffLoginRequest, TokenResponse
from khetsetu_shared.contracts.common import Actor

HTTP_ERROR_THRESHOLD = 400
UNREACHABLE_MESSAGE = "Cannot reach the server. Please try again."
UNEXPECTED_MESSAGE = "Something went wrong. Please try again."


class ApiError(Exception):
    """A failed gateway call, with a message that is safe to show to the user."""

    def __init__(self, message: str) -> None:
        """Keep the user-facing message."""
        super().__init__(message)
        self.message = message


class ApiClient:
    """Wraps gateway calls and turns failures into ``ApiError``."""

    def __init__(self, http_client: httpx.Client) -> None:
        """Use an HTTP client whose base URL is the gateway."""
        self._http_client = http_client

    def login_staff(self, username: str, password: str) -> TokenResponse:
        """Log in an admin or field agent."""
        body = StaffLoginRequest(username=username, password=password)
        return TokenResponse.model_validate(self._post("/api/v1/auth/login", body.model_dump()))

    def login_farmer(self, phone: str, pin: str) -> TokenResponse:
        """Log in a farmer."""
        body = FarmerLoginRequest(phone=phone, pin=pin)
        payload = self._post("/api/v1/auth/farmer-login", body.model_dump())
        return TokenResponse.model_validate(payload)

    def fetch_current_actor(self, access_token: str) -> Actor:
        """Return the person the token belongs to."""
        response = self._send("GET", "/api/v1/auth/me", access_token=access_token)
        return Actor.model_validate(response)

    def _post(self, path: str, body: dict) -> dict:
        return self._send("POST", path, json=body)

    def _send(
        self, method: str, path: str, json: dict | None = None, access_token: str | None = None
    ) -> dict:
        headers = {"Authorization": f"Bearer {access_token}"} if access_token else {}
        try:
            response = self._http_client.request(method, path, json=json, headers=headers)
        except httpx.HTTPError as error:
            raise ApiError(UNREACHABLE_MESSAGE) from error
        if response.status_code >= HTTP_ERROR_THRESHOLD:
            raise ApiError(self._read_error_message(response))
        return response.json()

    @staticmethod
    def _read_error_message(response: httpx.Response) -> str:
        try:
            return response.json()["error"]["message"]
        except (ValueError, KeyError, TypeError):
            return UNEXPECTED_MESSAGE
