from datetime import UTC, datetime

import httpx
from app.clients.api_client import ApiClient
from app.clients.chat_api import ChatApi
from app.controllers.chat_controller import ChatController
from app.core.chat_session import ChatSession
from app.core.session_manager import SessionManager
from khetsetu_shared.contracts.auth import TokenResponse
from khetsetu_shared.contracts.common import Role

NOW = datetime.now(UTC).isoformat()
HISTORY = [
    {"role": "USER", "text": "When to sow wheat?", "created_at": NOW},
    {"role": "ASSISTANT", "text": "In November.", "created_at": NOW},
]


def controller(handler):
    api = ApiClient(httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler)))
    session = SessionManager({})
    session.store_login(
        TokenResponse(access_token="tok", token_type="bearer", expires_in=60, role=Role.FARMER)
    )
    chat_session = ChatSession({})
    return ChatController(ChatApi(api), session, chat_session), chat_session


def test_earlier_messages_are_shown_once_and_before_new_ones():
    calls = []

    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json=HISTORY)

    chat, chat_session = controller(handler)
    chat_session.add_user_message("new question")
    assert chat.load_history() is None and chat.load_history() is None
    assert calls == ["/api/v1/chat/history"]
    assert chat_session.history()[0] == ("user", "When to sow wheat?")
    assert chat_session.last_question() == "new question"


def test_a_failed_history_load_is_reported_and_tried_again_later():
    chat, chat_session = controller(
        lambda _: httpx.Response(502, json={"error": {"code": "X", "message": "Try again"}})
    )
    assert chat.load_history() == "Try again"
    assert not chat_session.is_history_loaded()
