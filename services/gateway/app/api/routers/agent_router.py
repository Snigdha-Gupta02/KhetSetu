"""Field agent routes (admin only)."""

from __future__ import annotations

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.people import AgentCreate, AgentRead

from app.api.dependencies import AdminDep, ContainerDep, PageDep

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post(
    "",
    response_model=AgentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a field agent",
)
async def create_agent(
    new_agent: AgentCreate, actor: AdminDep, container: ContainerDep
) -> AgentRead:
    """Create a field agent."""
    return await container.agents.create_agent(actor, new_agent)


@router.get("", response_model=Page[AgentRead], summary="List field agents")
async def list_agents(actor: AdminDep, page: PageDep, container: ContainerDep) -> Page[AgentRead]:
    """List field agents."""
    return await container.agents.list_agents(actor, page)
