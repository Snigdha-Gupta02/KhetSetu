"""Chat calls to the gateway."""

from __future__ import annotations

from khetsetu_shared.contracts.chat import (
    ChatMessageRead,
    ChatRequest,
    ChatResponse,
    ConfirmRequest,
)

from app.clients.api_client import ApiClient

CHAT_PATH = "/api/v1/chat"
CONFIRM_PATH = "/api/v1/chat/confirm"
HISTORY_PATH = "/api/v1/chat/history"


class ChatApi:
    """Sends chat messages and Yes or No answers."""

    def __init__(self, api_client: ApiClient) -> None:
        """Use the shared gateway client."""
        self._api = api_client

    def send(self, token: str, request: ChatRequest) -> ChatResponse:
        """Send a typed message."""
        payload = self._api.call(
            "POST", CHAT_PATH, body=request.model_dump(mode="json"), access_token=token
        )
        return ChatResponse.model_validate(payload)

    def confirm(self, token: str, request: ConfirmRequest) -> ChatResponse:
        """Send the answer to a summary."""
        payload = self._api.call(
            "POST", CONFIRM_PATH, body=request.model_dump(mode="json"), access_token=token
        )
        return ChatResponse.model_validate(payload)

    def history(self, token: str) -> list[ChatMessageRead]:
        """Fetch the person's earlier chatbot messages."""
        payload = self._api.call("GET", HISTORY_PATH, access_token=token)
        return [ChatMessageRead.model_validate(item) for item in payload]
