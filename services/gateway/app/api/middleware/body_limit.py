"""Rejects request bodies that are bigger than the limit."""

from __future__ import annotations

from khetsetu_shared.error_responses import build_error_response
from khetsetu_shared.errors import PayloadTooLargeError
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

TOO_LARGE_MESSAGE = "Request body is too large"


class BodySizeLimitMiddleware:
    """Checks the declared length first, then counts the bytes actually received."""

    def __init__(self, app: ASGIApp, max_body_bytes: int) -> None:
        """Wrap the next app with a size limit."""
        self._app = app
        self._max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Reject oversized requests before or while the body is read."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length")
        if declared is not None and declared.isdigit() and int(declared) > self._max_body_bytes:
            error = PayloadTooLargeError(TOO_LARGE_MESSAGE)
            await build_error_response(error)(scope, receive, send)
            return
        received = 0

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > self._max_body_bytes:
                raise PayloadTooLargeError(TOO_LARGE_MESSAGE)
            return message

        await self._app(scope, counting_receive, send)
