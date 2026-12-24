"""Small authorization and paging checks shared by services."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Actor, PageRequest, Role
from khetsetu_shared.errors import (
    ConfirmationRequiredError,
    PermissionDeniedError,
    ValidationAppError,
)


def require_role(actor: Actor, *allowed_roles: Role) -> None:
    """Raise if the actor's role is not one of the allowed roles."""
    if actor.role not in allowed_roles:
        raise PermissionDeniedError("You are not allowed to do this")


def require_page_within_limit(page: PageRequest, max_page_size: int) -> None:
    """Raise if the requested page is bigger than the limit."""
    if page.limit > max_page_size:
        raise ValidationAppError(f"limit must be at most {max_page_size}")


def require_confirmation(warnings: list[str], is_acknowledged: bool) -> None:
    """Raise with the warnings unless the user has already confirmed them."""
    if warnings and not is_acknowledged:
        raise ConfirmationRequiredError("; ".join(warnings))
