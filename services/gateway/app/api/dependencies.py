"""Request-level dependencies of the gateway API."""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, Header, Query, Request
from khetsetu_shared.contracts.common import DEFAULT_PAGE_SIZE, Actor, PageRequest, Role
from khetsetu_shared.errors import AuthenticationError, PermissionDeniedError, ValidationAppError

from app.container import GatewayContainer

BEARER_PREFIX = "bearer "


def get_container(request: Request) -> GatewayContainer:
    """Return the service container of the running app."""
    return request.app.state.container


ContainerDep = Annotated[GatewayContainer, Depends(get_container)]


def get_current_actor(
    container: ContainerDep,
    authorization: Annotated[str | None, Header()] = None,
) -> Actor:
    """Return the person identified by the bearer token."""
    if authorization is None or not authorization.lower().startswith(BEARER_PREFIX):
        raise AuthenticationError("Missing access token")
    return container.token_codec.decode(authorization[len(BEARER_PREFIX) :].strip())


ActorDep = Annotated[Actor, Depends(get_current_actor)]


def require_roles(*allowed_roles: Role) -> Callable[[Actor], Actor]:
    """Build a dependency that only lets the given roles through."""

    def check_role(actor: ActorDep) -> Actor:
        if actor.role not in allowed_roles:
            raise PermissionDeniedError("You are not allowed to do this")
        return actor

    return check_role


def get_page_request(
    request: Request,
    limit: Annotated[int, Query(ge=1)] = DEFAULT_PAGE_SIZE,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PageRequest:
    """Read the paging query values and enforce the page size cap."""
    max_page_size = request.app.state.max_page_size
    if limit > max_page_size:
        raise ValidationAppError(f"limit must be at most {max_page_size}")
    return PageRequest(limit=limit, offset=offset)


PageDep = Annotated[PageRequest, Depends(get_page_request)]
AdminDep = Annotated[Actor, Depends(require_roles(Role.ADMIN))]
AgentDep = Annotated[Actor, Depends(require_roles(Role.AGENT))]
StaffDep = Annotated[Actor, Depends(require_roles(Role.ADMIN, Role.AGENT))]
FarmerDep = Annotated[Actor, Depends(require_roles(Role.FARMER))]
