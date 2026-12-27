"""Transport to another service: headers, timing and error translation."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx
from pydantic import BaseModel

from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.errors import UpstreamServiceError, error_from_code
from khetsetu_shared.headers import (
    ACTOR_ID_HEADER,
    ACTOR_ROLE_HEADER,
    ACTOR_SOURCE_HEADER,
    INTERNAL_KEY_HEADER,
)
from khetsetu_shared.request_context import REQUEST_ID_HEADER, get_request_id

logger = logging.getLogger(__name__)

API_PREFIX = "/internal/v1"
HTTP_ERROR_THRESHOLD = 400
NO_CONTENT = 204
MILLISECONDS_PER_SECOND = 1000


@dataclass(frozen=True)
class _Request:
    method: str
    path: str
    actor: Actor | None
    body: BaseModel | None
    params: dict[str, Any] | None


class ServiceHttp:
    """Sends requests to an internal service and turns failures into domain errors."""

    def __init__(
        self, http_client: httpx.AsyncClient, internal_api_key: str, service_name: str
    ) -> None:
        """Use an HTTP client whose base URL is the target service."""
        self._http_client = http_client
        self._internal_api_key = internal_api_key
        self._service_name = service_name

    async def get(
        self, path: str, *, actor: Actor | None = None, params: dict[str, Any] | None = None
    ) -> Any:
        """Read from the service and return the decoded JSON reply."""
        return await self._send(_Request("GET", path, actor, None, params))

    async def post(
        self, path: str, *, actor: Actor | None = None, body: BaseModel | None = None
    ) -> Any:
        """Send data to the service and return the decoded JSON reply."""
        return await self._send(_Request("POST", path, actor, body, None))

    async def put(
        self, path: str, *, actor: Actor | None = None, body: BaseModel | None = None
    ) -> Any:
        """Replace data in the service and return the decoded JSON reply."""
        return await self._send(_Request("PUT", path, actor, body, None))

    async def _send(self, request: _Request) -> Any:
        """Send one request and return the decoded JSON reply.

        Raises:
            UpstreamServiceError: If the service is unreachable or replies badly.
            AppError: The matching error if the service reports one.

        """
        method, path = request.method, request.path
        started = time.perf_counter()
        try:
            response = await self._http_client.request(
                method,
                API_PREFIX + path,
                headers=self._build_headers(request.actor),
                content=request.body.model_dump_json() if request.body is not None else None,
                params=request.params,
            )
        except httpx.HTTPError as error:
            logger.error("%s call failed: %s %s", self._service_name, method, path)
            raise UpstreamServiceError(f"{self._service_name} is unavailable") from error
        elapsed_ms = (time.perf_counter() - started) * MILLISECONDS_PER_SECOND
        logger.info(
            "%s %s %s -> %s in %.0f ms",
            self._service_name,
            method,
            path,
            response.status_code,
            elapsed_ms,
        )
        return self._read_body(response)

    def _build_headers(self, actor: Actor | None) -> dict[str, str]:
        headers = {
            INTERNAL_KEY_HEADER: self._internal_api_key,
            REQUEST_ID_HEADER: get_request_id(),
            "Content-Type": "application/json",
        }
        if actor is not None:
            headers[ACTOR_ID_HEADER] = str(actor.id)
            headers[ACTOR_ROLE_HEADER] = actor.role.value
            headers[ACTOR_SOURCE_HEADER] = actor.source.value
        return headers

    @staticmethod
    def _read_body(response: httpx.Response) -> Any:
        if response.status_code == NO_CONTENT:
            return None
        try:
            body = response.json()
        except ValueError as error:
            raise UpstreamServiceError("Service sent an unreadable reply") from error
        if response.status_code < HTTP_ERROR_THRESHOLD:
            return body
        try:
            details = body["error"]
            code, message = details["code"], details["message"]
        except (KeyError, TypeError) as error:
            raise UpstreamServiceError("Service sent an unexpected error") from error
        raise error_from_code(code, message)
