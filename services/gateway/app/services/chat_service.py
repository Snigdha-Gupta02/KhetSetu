"""Chat entry point of the gateway: limits how many model calls run at once."""

from __future__ import annotations

from khetsetu_shared.contracts.chat import (
    ChatMessageRead,
    ChatRequest,
    ChatResponse,
    ConfirmRequest,
)
from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.contracts.voice import VoiceRequest, VoiceResponse

from app.clients.ai_client import AiClient
from app.core.concurrency_limiter import ConcurrencyLimiter


class ChatService:
    """Passes chat to the orchestrator within the model concurrency cap."""

    def __init__(self, ai_client: AiClient, limiter: ConcurrencyLimiter) -> None:
        """Receive collaborators; none is created here."""
        self._ai_client = ai_client
        self._limiter = limiter

    async def chat(self, actor: Actor, request: ChatRequest) -> ChatResponse:
        """Send a message; it may call the model, so it takes a slot."""
        async with self._limiter.slot():
            return await self._ai_client.chat(actor, request)

    async def voice(self, actor: Actor, request: VoiceRequest) -> VoiceResponse:
        """Send a recording; it calls the model more than once, but takes one slot."""
        async with self._limiter.slot():
            return await self._ai_client.voice(actor, request)

    async def confirm(self, actor: Actor, request: ConfirmRequest) -> ChatResponse:
        """Send Yes or No; this never calls the model."""
        return await self._ai_client.confirm(actor, request)

    async def history(self, actor: Actor) -> list[ChatMessageRead]:
        """Return the person's earlier chatbot messages; this never calls the model."""
        return await self._ai_client.history(actor)
