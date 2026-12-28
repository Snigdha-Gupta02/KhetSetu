"""Internal routes for the farmer chatbot's context and questions."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Response, status
from khetsetu_shared.contracts.advice import AskAgentRequest, FarmContext

from app.api.dependencies import ActorDep, ContainerDep

router = APIRouter(tags=["advice"])


@router.get(
    "/farmers/{farmer_id}/farm-context",
    response_model=FarmContext,
    summary="A farmer's fields and crops for the chatbot",
)
async def farm_context(farmer_id: UUID, actor: ActorDep, container: ContainerDep) -> FarmContext:
    """Return the fields, soil, irrigation and crops of a farmer the caller may see."""
    return await container.farm_context.get_context(actor, farmer_id)


@router.post(
    "/questions",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Ask my field agent",
)
async def ask_agent(request: AskAgentRequest, actor: ActorDep, container: ContainerDep) -> Response:
    """Create a task for the farmer's field agent with the question."""
    await container.questions.ask_agent(actor, request)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
