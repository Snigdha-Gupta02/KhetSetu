"""Chat calls to the AI orchestrator."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.chat import (
    ChatMessageRead,
    ChatRequest,
    ChatResponse,
    ConfirmRequest,
)
from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.contracts.scheme import SchemeRules
from khetsetu_shared.contracts.voice import VoiceRequest, VoiceResponse
from khetsetu_shared.service_http import ServiceHttp


class AiClient:
    """Sends chat messages and answers on behalf of an actor."""

    def __init__(self, ai_http: ServiceHttp) -> None:
        """Use the transport to the orchestrator."""
        self._ai_http = ai_http

    async def chat(self, actor: Actor, request: ChatRequest) -> ChatResponse:
        """Send a typed message."""
        payload = await self._ai_http.post("/chat", actor=actor, body=request)
        return ChatResponse.model_validate(payload)

    async def voice(self, actor: Actor, request: VoiceRequest) -> VoiceResponse:
        """Send a recording."""
        payload = await self._ai_http.post("/chat/voice", actor=actor, body=request)
        return VoiceResponse.model_validate(payload)

    async def confirm(self, actor: Actor, request: ConfirmRequest) -> ChatResponse:
        """Send the Yes or No answer."""
        payload = await self._ai_http.post("/chat/confirm", actor=actor, body=request)
        return ChatResponse.model_validate(payload)

    async def propose_rules(self, actor: Actor, scheme_id: UUID) -> SchemeRules:
        """Ask the model to propose eligibility rules for a scheme."""
        payload = await self._ai_http.post(f"/schemes/{scheme_id}/propose-rules", actor=actor)
        return SchemeRules.model_validate(payload)

    async def history(self, actor: Actor) -> list[ChatMessageRead]:
        """Fetch the person's earlier chatbot messages."""
        payload = await self._ai_http.get("/chat/history", actor=actor)
        return [ChatMessageRead.model_validate(item) for item in payload]
