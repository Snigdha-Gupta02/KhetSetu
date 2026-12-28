"""Internal routes for field agents."""

from __future__ import annotations

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.people import AgentCreate, AgentRead

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post(
    "",
    response_model=AgentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a field agent",
)
async def create_agent(
    new_agent: AgentCreate, actor: ActorDep, container: ContainerDep
) -> AgentRead:
    """Create a field agent (admin only)."""
    return await container.users.create_agent(actor, new_agent)


@router.get("", response_model=Page[AgentRead], summary="List field agents")
async def list_agents(actor: ActorDep, page: PageDep, container: ContainerDep) -> Page[AgentRead]:
    """List field agents (admin only)."""
    return await container.users.list_agents(actor, page)
