import pytest
from app.core.rate_limiter import SlidingWindowRateLimiter
from khetsetu_shared.errors import RateLimitError
from khetsetu_shared.testing import ManualClock


def test_requests_over_limit_are_rejected_then_allowed_after_window():
    clock = ManualClock()
    limiter = SlidingWindowRateLimiter(2, 10, clock)
    limiter.check("a")
    limiter.check("a")
    with pytest.raises(RateLimitError):
        limiter.check("a")
    clock.now = 10
    limiter.check("a")


def test_clients_are_counted_separately():
    limiter = SlidingWindowRateLimiter(1, 10, ManualClock())
    limiter.check("a")
    limiter.check("b")
    with pytest.raises(RateLimitError):
        limiter.check("a")
