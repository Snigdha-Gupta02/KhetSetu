"""Stops requests that take too long."""

from __future__ import annotations

import asyncio
import logging

from khetsetu_shared.error_responses import build_error_response
from khetsetu_shared.errors import RequestTimeoutError
from starlette.types import ASGIApp, Message, Receive, Scope, Send

logger = logging.getLogger(__name__)


class RequestTimeoutMiddleware:
    """Cancels a request after a time limit and answers with a timeout error."""

    def __init__(self, app: ASGIApp, timeout_seconds: float) -> None:
        """Wrap the next app with a time limit."""
        self._app = app
        self._timeout_seconds = timeout_seconds

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Run the request within the time limit."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        has_started_response = False

        async def tracking_send(message: Message) -> None:
            nonlocal has_started_response
            if message["type"] == "http.response.start":
                has_started_response = True
            await send(message)

        try:
            async with asyncio.timeout(self._timeout_seconds):
                await self._app(scope, receive, tracking_send)
        except TimeoutError:
            logger.error("Request exceeded %s seconds", self._timeout_seconds)
            if not has_started_response:
                error = RequestTimeoutError("The request took too long")
                await build_error_response(error)(scope, receive, send)
