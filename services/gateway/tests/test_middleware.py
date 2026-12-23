import asyncio

from app.api.middleware.body_limit import BodySizeLimitMiddleware
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.timeout import RequestTimeoutMiddleware
from app.core.rate_limiter import SlidingWindowRateLimiter
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from khetsetu_shared.error_responses import register_exception_handlers
from khetsetu_shared.middleware import RequestIdMiddleware


def build_app(timeout=5.0, max_body=100, limit=100, login_limit=2) -> TestClient:
    app = FastAPI()
    register_exception_handlers(app)

    @app.post("/echo")
    async def echo(request: Request) -> dict:
        return {"size": len(await request.body())}

    @app.get("/slow")
    async def slow() -> dict:
        await asyncio.sleep(1)
        return {}

    @app.post("/api/v1/auth/login")
    async def login() -> dict:
        return {}

    app.add_middleware(RequestTimeoutMiddleware, timeout_seconds=timeout)
    app.add_middleware(BodySizeLimitMiddleware, max_body_bytes=max_body)
    app.add_middleware(
        RateLimitMiddleware,
        general_limiter=SlidingWindowRateLimiter(limit, 60),
        login_limiter=SlidingWindowRateLimiter(login_limit, 60),
    )
    app.add_middleware(RequestIdMiddleware)
    return TestClient(app, raise_server_exceptions=False)


def test_declared_oversized_body_is_rejected():
    response = build_app().post("/echo", content=b"x" * 101)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_streamed_oversized_body_is_rejected():
    def chunks():
        yield b"x" * 60
        yield b"x" * 60

    assert build_app().post("/echo", content=chunks()).status_code == 413


def test_body_within_limit_passes():
    assert build_app().post("/echo", content=b"x" * 100).json() == {"size": 100}


def test_slow_request_times_out_with_standard_body():
    response = build_app(timeout=0.1).get("/slow")
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "REQUEST_TIMEOUT"


def test_general_rate_limit_returns_429():
    client = build_app(limit=2)
    assert client.post("/echo", content=b"a").status_code == 200
    assert client.post("/echo", content=b"a").status_code == 200
    response = client.post("/echo", content=b"a")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "RATE_LIMITED"


def test_login_route_has_its_own_stricter_limit():
    client = build_app(limit=100, login_limit=2)
    codes = [client.post("/api/v1/auth/login").status_code for _ in range(3)]
    assert codes == [200, 200, 429]
    assert client.post("/echo", content=b"a").status_code == 200
