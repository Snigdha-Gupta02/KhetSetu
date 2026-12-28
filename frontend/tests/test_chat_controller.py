from uuid import uuid4

import httpx
import pytest
from app.clients.api_client import ApiClient
from app.clients.chat_api import ChatApi
from app.controllers.chat_controller import SPEECH_UNAVAILABLE, ChatController
from app.controllers.outcome import INVALID_INPUT_MESSAGE
from app.core.chat_session import ASSISTANT, USER, ChatSession
from app.core.session_manager import SessionManager
from khetsetu_shared.contracts.auth import TokenResponse
from khetsetu_shared.contracts.common import Language, Role

THREAD = str(uuid4())


def reply(outcome: str, message: str = "ok") -> dict:
    return {"thread_id": THREAD, "outcome": outcome, "message": message}


def build(handler):
    storage: dict = {}
    session = SessionManager(storage)
    session.store_login(
        TokenResponse(access_token="tok", token_type="bearer", expires_in=60, role=Role.AGENT)
    )
    http = httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler))
    chat_session = ChatSession(storage)
    controller = ChatController(ChatApi(ApiClient(http)), session, chat_session)
    return controller, chat_session, session, storage


def test_summary_waits_for_an_answer_and_keeps_the_thread():
    controller, chat, _, _ = build(
        lambda _: httpx.Response(200, json=reply("CONFIRMATION", "Save?"))
    )
    assert controller.send_message("Ramesh urea 1350", Language.EN) is None
    assert chat.history() == [(USER, "Ramesh urea 1350"), (ASSISTANT, "Save?")]
    assert chat.is_waiting_for_answer()
    assert str(chat.thread_id()) == THREAD


def test_follow_up_message_continues_the_same_thread():
    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(request.read())
        return httpx.Response(200, json=reply("QUESTION", "Which amount?"))

    controller, _, _, _ = build(handler)
    controller.send_message("first", Language.EN)
    controller.send_message("second", Language.HI)
    assert THREAD.encode() not in bodies[0]
    assert THREAD.encode() in bodies[1]
    assert b'"HI"' in bodies[1]


def test_answering_sends_the_choice_and_stops_waiting_when_saved():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/confirm"):
            seen["body"] = request.read()
            return httpx.Response(200, json=reply("SAVED", "Saved."))
        return httpx.Response(200, json=reply("CONFIRMATION", "Save?"))

    controller, chat, _, _ = build(handler)
    controller.send_message("x", Language.EN)
    assert controller.confirm() is None
    assert b'"confirmed":true' in seen["body"].replace(b" ", b"")
    assert not chat.is_waiting_for_answer()


def test_expired_summary_shows_the_error_and_stops_waiting():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/confirm"):
            body = {"error": {"code": "NOT_FOUND", "message": "Nothing is waiting"}}
            return httpx.Response(404, json=body)
        return httpx.Response(200, json=reply("CONFIRMATION"))

    controller, chat, _, _ = build(handler)
    controller.send_message("x", Language.EN)
    assert controller.confirm() == "Nothing is waiting"
    assert not chat.is_waiting_for_answer()


def test_model_failure_is_shown_and_the_message_stays_in_the_history():
    body = {
        "error": {"code": "UPSTREAM_ERROR", "message": "Something went wrong. Please try again."}
    }
    controller, chat, _, _ = build(lambda _: httpx.Response(502, json=body))
    assert controller.send_message("x", Language.EN) == "Something went wrong. Please try again."
    assert chat.history() == [(USER, "x")]


@pytest.mark.parametrize("text", ["", "x" * 1001])
def test_unacceptable_text_never_reaches_the_gateway(text):
    calls = []
    controller, _, _, _ = build(lambda request: calls.append(request))
    assert controller.send_message(text, Language.EN) == INVALID_INPUT_MESSAGE
    assert calls == []


def test_logging_out_forgets_the_conversation():
    controller, chat, session, storage = build(lambda _: httpx.Response(200, json=reply("REPLY")))
    controller.send_message("x", Language.EN)
    session.clear()
    assert storage == {}


VOICE_REPLY = {
    "transcript": "When should I sow wheat?",
    "reply": reply("REPLY", "Sow wheat in November."),
    "speech": {"data": "UklGRnNwZWVjaA==", "mime_type": "audio/wav"},
}


def test_a_recording_shows_what_was_heard_and_answers_by_audio():
    controller, chat, _, _ = build(lambda _: httpx.Response(200, json=VOICE_REPLY))
    assert controller.send_voice(b"RIFFwave", Language.EN) is None
    assert chat.history() == [
        (USER, "When should I sow wheat?"),
        (ASSISTANT, "Sow wheat in November."),
    ]
    assert chat.spoken_reply(0) is None
    assert chat.spoken_reply(1).to_bytes() == b"RIFFspeech"
    assert chat.take_fresh_index() == 1
    assert chat.take_fresh_index() is None


def test_a_reply_without_speech_stays_text():
    body = {**VOICE_REPLY, "speech": None}
    controller, chat, _, _ = build(lambda _: httpx.Response(200, json=body))
    controller.send_voice(b"RIFFwave", Language.EN)
    assert chat.spoken_reply(1) is None and chat.take_fresh_index() is None
    assert chat.take_notice() == SPEECH_UNAVAILABLE
    assert chat.take_notice() is None


def test_a_recording_is_sent_as_wav_text_to_the_voice_route():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = request.read()
        return httpx.Response(200, json=VOICE_REPLY)

    controller, _, _, _ = build(handler)
    controller.send_voice(b"RIFFwave", Language.HI)
    assert seen["path"] == "/api/v1/chat/voice"
    assert b'"audio/wav"' in seen["body"] and b'"HI"' in seen["body"]


def test_a_recording_that_is_too_long_never_reaches_the_gateway():
    calls = []
    controller, chat, _, _ = build(lambda request: calls.append(request))
    assert "too long" in controller.send_voice(b"a" * 700_000, Language.EN)
    assert calls == [] and chat.history() == []


def test_a_gateway_error_is_shown_and_nothing_is_added_to_the_conversation():
    body = {"error": {"code": "ASSISTANT_UNAVAILABLE", "message": "Not set up yet."}}
    controller, chat, _, _ = build(lambda _: httpx.Response(503, json=body))
    assert controller.send_voice(b"RIFFwave", Language.EN) == "Not set up yet."
    assert chat.history() == []


def test_the_recorder_gets_a_new_key_after_each_recording():
    _, chat, _, _ = build(lambda _: httpx.Response(200, json=VOICE_REPLY))
    first = chat.recorder_key()
    chat.reset_recorder()
    assert chat.recorder_key() != first


def test_clearing_the_chat_starts_a_new_conversation():
    controller, chat, _, _ = build(lambda _: httpx.Response(200, json=VOICE_REPLY))
    controller.send_voice(b"RIFFwave", Language.EN)
    chat.clear()
    assert chat.history() == [] and chat.thread_id() is None
    assert chat.spoken_reply(1) is None and chat.is_history_loaded()
    assert not chat.is_waiting_for_answer()


def test_the_farmer_and_kind_chosen_on_screen_go_in_front_of_what_is_typed():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read()
        return httpx.Response(200, json=reply("CONFIRMATION", "Save?"))

    controller, chat, _, _ = build(handler)
    controller.send_message("North Field, urea, 1350", Language.EN, "Expense for farmer Ramesh:")
    assert b"Expense for farmer Ramesh: North Field, urea, 1350" in seen["body"]
    assert chat.history()[0] == (USER, "Expense for farmer Ramesh: North Field, urea, 1350")


def test_a_spoken_entry_carries_the_same_opening_words():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read()
        return httpx.Response(200, json=VOICE_REPLY)

    controller, chat, _, _ = build(handler)
    controller.send_voice(b"RIFFwave", Language.EN, "Field for farmer Ramesh:")
    assert b'"context":"Field for farmer Ramesh:"' in seen["body"]
    assert chat.history()[0] == (USER, "Field for farmer Ramesh: When should I sow wheat?")
