"""Chat routes."""

from __future__ import annotations

from fastapi import APIRouter
from khetsetu_shared.contracts.chat import ChatRequest, ChatResponse, ConfirmRequest

from app.api.dependencies import ActorDep, ContainerDep

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse, summary="Send a chat message")
async def send_message(
    request: ChatRequest, actor: ActorDep, container: ContainerDep
) -> ChatResponse:
    """Run a message through the supervisor and the right agent."""
    return await container.chat.chat(actor, request)


@router.post("/confirm", response_model=ChatResponse, summary="Answer Yes or No to a summary")
async def confirm(
    request: ConfirmRequest, actor: ActorDep, container: ContainerDep
) -> ChatResponse:
    """Save the waiting entry on Yes; drop it on No."""
    return await container.confirmation.confirm(actor, request)
