"""Application factory of the gateway."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, FastAPI
from khetsetu_shared.error_responses import register_exception_handlers
from khetsetu_shared.logging_setup import configure_logging
from khetsetu_shared.middleware import RequestIdMiddleware

from app.api.middleware.body_limit import BodySizeLimitMiddleware
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.timeout import RequestTimeoutMiddleware
from app.api.routers import (
    agent_router,
    auth_router,
    chat_router,
    expense_router,
    farmer_router,
    field_router,
    income_router,
    master_router,
    notification_router,
    report_router,
    scheme_router,
)
from app.container import GatewayContainer, build_container
from app.core.config import GatewaySettings
from app.core.rate_limiter import SlidingWindowRateLimiter

logger = logging.getLogger(__name__)

API_PREFIX = "/api/v1"


def _add_protection(app: FastAPI, settings: GatewaySettings) -> None:
    window = settings.rate_limit_window_seconds
    app.add_middleware(RequestTimeoutMiddleware, timeout_seconds=settings.request_timeout_seconds)
    app.add_middleware(BodySizeLimitMiddleware, max_body_bytes=settings.max_request_body_bytes)
    app.add_middleware(
        RateLimitMiddleware,
        general_limiter=SlidingWindowRateLimiter(settings.rate_limit_requests, window),
        login_limiter=SlidingWindowRateLimiter(settings.login_rate_limit_requests, window),
    )
    app.add_middleware(RequestIdMiddleware)


def create_app(
    settings: GatewaySettings | None = None, container: GatewayContainer | None = None
) -> FastAPI:
    """Create the gateway app.

    Args:
        settings: Settings to use; read from the environment when omitted.
        container: Ready-made services, used by tests instead of a real core service.

    """
    settings = settings or GatewaySettings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with (
            httpx.AsyncClient(
                base_url=settings.core_service_url, timeout=settings.upstream_timeout_seconds
            ) as core_client,
            httpx.AsyncClient(
                base_url=settings.ai_service_url, timeout=settings.ai_timeout_seconds
            ) as ai_client,
        ):
            app.state.container = build_container(settings, core_client, ai_client)
            logger.info("Gateway started")
            yield

    app = FastAPI(title="KhetSetu gateway", lifespan=None if container else lifespan)
    app.state.max_page_size = settings.max_page_size
    if container is not None:
        app.state.container = container
    api = APIRouter(prefix=API_PREFIX)
    for router in (
        auth_router,
        agent_router,
        farmer_router,
        field_router,
        expense_router,
        master_router,
        income_router,
        report_router,
        scheme_router,
        notification_router,
        chat_router,
    ):
        api.include_router(router.router)
    app.include_router(api)
    register_exception_handlers(app)
    _add_protection(app, settings)
    return app
