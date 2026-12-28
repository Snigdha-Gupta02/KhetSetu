"""Rejects clients that send too many requests."""

from __future__ import annotations

from khetsetu_shared.error_responses import build_error_response
from khetsetu_shared.errors import RateLimitError
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.rate_limiter import SlidingWindowRateLimiter

UNKNOWN_CLIENT = "unknown"
LOGIN_PATH_SUFFIXES = ("/auth/login", "/auth/farmer-login")


class RateLimitMiddleware:
    """Applies a general limit, and a stricter one on login routes."""

    def __init__(
        self,
        app: ASGIApp,
        general_limiter: SlidingWindowRateLimiter,
        login_limiter: SlidingWindowRateLimiter,
    ) -> None:
        """Wrap the next app with the two limiters."""
        self._app = app
        self._general_limiter = general_limiter
        self._login_limiter = login_limiter

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Count the request, then pass it on or reject it."""
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        limiter = self._pick_limiter(scope["path"])
        client = scope.get("client")
        try:
            limiter.check(client[0] if client else UNKNOWN_CLIENT)
        except RateLimitError as error:
            await build_error_response(error)(scope, receive, send)
            return
        await self._app(scope, receive, send)

    def _pick_limiter(self, path: str) -> SlidingWindowRateLimiter:
        if path.endswith(LOGIN_PATH_SUFFIXES):
            return self._login_limiter
        return self._general_limiter
