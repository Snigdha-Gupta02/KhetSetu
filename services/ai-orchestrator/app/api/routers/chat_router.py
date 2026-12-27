"""Chat routes."""

from __future__ import annotations

from fastapi import APIRouter
from khetsetu_shared.contracts.chat import (
    ChatMessageRead,
    ChatRequest,
    ChatResponse,
    ConfirmRequest,
)
from khetsetu_shared.contracts.voice import VoiceRequest, VoiceResponse

from app.api.dependencies import ActorDep, ContainerDep

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse, summary="Send a chat message")
async def send_message(
    request: ChatRequest, actor: ActorDep, container: ContainerDep
) -> ChatResponse:
    """Run a message through the supervisor and the right agent."""
    return await container.chat.chat(actor, request)


@router.post("/voice", response_model=VoiceResponse, summary="Send a spoken message")
async def send_voice(
    request: VoiceRequest, actor: ActorDep, container: ContainerDep
) -> VoiceResponse:
    """Listen to a recording, answer it like a typed message and speak the reply."""
    return await container.voice.talk(actor, request)


@router.post("/confirm", response_model=ChatResponse, summary="Answer Yes or No to a summary")
async def confirm(
    request: ConfirmRequest, actor: ActorDep, container: ContainerDep
) -> ChatResponse:
    """Save the waiting entry on Yes; drop it on No."""
    return await container.confirmation.confirm(actor, request)


@router.get("/history", response_model=list[ChatMessageRead], summary="My earlier chatbot messages")
async def history(actor: ActorDep, container: ContainerDep) -> list[ChatMessageRead]:
    """Return the caller's latest chatbot messages, oldest first."""
    return await container.chat.history(actor)
