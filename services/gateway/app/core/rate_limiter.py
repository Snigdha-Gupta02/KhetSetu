"""Per-client sliding window rate limit."""

from __future__ import annotations

import time
from collections import deque
from collections.abc import Callable

from khetsetu_shared.errors import RateLimitError

MAX_TRACKED_CLIENTS = 10_000


class SlidingWindowRateLimiter:
    """Allows a fixed number of requests per client in a time window."""

    def __init__(
        self,
        max_requests: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Set the request limit, window length and time source."""
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._requests_by_client: dict[str, deque[float]] = {}

    def check(self, client_key: str) -> None:
        """Count one request.

        Raises:
            RateLimitError: If the client is over the limit.

        """
        now = self._clock()
        recent = self._requests_by_client.setdefault(client_key, deque())
        self._drop_expired(recent, now)
        if len(recent) >= self._max_requests:
            raise RateLimitError("Too many requests, please slow down")
        recent.append(now)
        if len(self._requests_by_client) > MAX_TRACKED_CLIENTS:
            self._forget_idle_clients(now)

    def _drop_expired(self, recent: deque[float], now: float) -> None:
        while recent and now - recent[0] >= self._window_seconds:
            recent.popleft()

    def _forget_idle_clients(self, now: float) -> None:
        for key, recent in list(self._requests_by_client.items()):
            self._drop_expired(recent, now)
            if not recent:
                del self._requests_by_client[key]
