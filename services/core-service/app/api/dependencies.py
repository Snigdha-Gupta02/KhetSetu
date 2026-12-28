"""Request-level dependencies of the core service API."""

from __future__ import annotations

import hmac
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query, Request
from khetsetu_shared.contracts.common import DEFAULT_PAGE_SIZE, Actor, PageRequest, Role, Source
from khetsetu_shared.errors import AuthenticationError
from khetsetu_shared.headers import (
    ACTOR_ID_HEADER,
    ACTOR_ROLE_HEADER,
    ACTOR_SOURCE_HEADER,
    INTERNAL_KEY_HEADER,
)

from app.container import ServiceContainer


def get_container(request: Request) -> ServiceContainer:
    """Return the service container of the running app."""
    return request.app.state.container


def require_internal_key(
    request: Request,
    supplied_key: Annotated[str | None, Header(alias=INTERNAL_KEY_HEADER)] = None,
) -> None:
    """Reject calls that do not carry the shared service key."""
    expected_key = request.app.state.internal_api_key
    if supplied_key is None or not hmac.compare_digest(supplied_key, expected_key):
        raise AuthenticationError("Invalid service credentials")


def get_actor(
    actor_id: Annotated[UUID | None, Header(alias=ACTOR_ID_HEADER)] = None,
    actor_role: Annotated[Role | None, Header(alias=ACTOR_ROLE_HEADER)] = None,
    actor_source: Annotated[Source, Header(alias=ACTOR_SOURCE_HEADER)] = Source.FORM,
) -> Actor:
    """Return the person the gateway verified for this call."""
    if actor_id is None or actor_role is None:
        raise AuthenticationError("Missing caller identity")
    return Actor(id=actor_id, role=actor_role, source=actor_source)


def get_page_request(
    limit: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PageRequest:
    """Read the paging query values."""
    return PageRequest(limit=limit, offset=offset)


ContainerDep = Annotated[ServiceContainer, Depends(get_container)]
ActorDep = Annotated[Actor, Depends(get_actor)]
PageDep = Annotated[PageRequest, Depends(get_page_request)]
