import httpx
from app.clients.api_client import ApiClient
from app.clients.scheme_api import NotificationApi, SchemeApi
from app.controllers.inbox_controller import InboxController
from app.controllers.scheme_controller import SchemeController
from app.core.session_manager import SessionManager
from khetsetu_shared.contracts.auth import TokenResponse
from khetsetu_shared.contracts.common import MatchResponse, Role

SCHEME_ID = "6f1c1e2e-1c1c-4c1c-8c1c-1c1c1c1c1c1c"
NOTIFICATION = {
    "id": SCHEME_ID,
    "type": "SCHEME_MATCH",
    "title": "You may qualify",
    "body": "Details",
    "status": "UNREAD",
    "created_at": "2026-01-10T09:00:00Z",
    "read_at": None,
}
SCHEME = {
    "name": "PM Kisan",
    "level": "CENTRAL",
    "link": "https://example.org",
    "source_text": "Up to 5 acres",
}


def session():
    manager = SessionManager({})
    manager.store_login(
        TokenResponse(access_token="tok", token_type="bearer", expires_in=60, role=Role.AGENT)
    )
    return manager


def client(handler):
    return ApiClient(
        httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler))
    )


def error(code, message, status=409):
    return httpx.Response(status, json={"error": {"code": code, "message": message}})


def test_proposed_rules_are_returned_for_review_and_not_saved():
    seen = []

    def handler(request):
        seen.append((request.method, request.url.path))
        return httpx.Response(200, json={"max_land": "5", "states": ["Bihar"]})

    proposal = SchemeController(SchemeApi(client(handler)), session()).propose_rules(SCHEME_ID)
    assert proposal.rules.states == ["Bihar"] and proposal.error is None
    assert seen == [("POST", f"/api/v1/schemes/{SCHEME_ID}/propose-rules")]


def test_a_failed_proposal_carries_the_message():
    controller = SchemeController(
        SchemeApi(client(lambda _: error("UPSTREAM_ERROR", "Something went wrong", 502))), session()
    )
    proposal = controller.propose_rules(SCHEME_ID)
    assert proposal.rules is None and proposal.error == "Something went wrong"


def test_an_invalid_scheme_never_reaches_the_gateway():
    calls = []
    controller = SchemeController(SchemeApi(client(lambda r: calls.append(r))), session())
    outcome = controller.create_scheme({**SCHEME, "level": "STATE"})
    assert outcome.error and not calls


def test_rules_that_contradict_never_reach_the_gateway():
    calls = []
    controller = SchemeController(SchemeApi(client(lambda r: calls.append(r))), session())
    assert controller.save_rules(SCHEME_ID, {"min_age": 60, "max_age": 18}).error
    assert not calls


def test_approving_twice_shows_the_conflict():
    controller = SchemeController(
        SchemeApi(client(lambda _: error("CONFLICT", "Only a draft scheme can be approved"))),
        session(),
    )
    assert controller.approve(SCHEME_ID).error == "Only a draft scheme can be approved"


def test_marking_applied_sends_the_response():
    seen = []

    def handler(request):
        seen.append((request.method, request.url.path, request.content))
        return httpx.Response(204)

    controller = SchemeController(SchemeApi(client(handler)), session())
    assert controller.set_response(SCHEME_ID, SCHEME_ID, MatchResponse.APPLIED).is_saved
    assert seen[0][0] == "PUT" and b"APPLIED" in seen[0][2]


def test_opening_a_notification_posts_to_read():
    seen = []

    def handler(request):
        seen.append((request.method, request.url.path))
        return httpx.Response(200, json={**NOTIFICATION, "status": "READ"})

    inbox = InboxController(NotificationApi(client(handler)), session())
    assert inbox.open_notification(SCHEME_ID).is_saved
    assert seen == [("POST", f"/api/v1/notifications/{SCHEME_ID}/read")]


def test_the_inbox_lists_and_counts():
    def handler(request):
        if request.url.path.endswith("unread-count"):
            return httpx.Response(200, json={"count": 1})
        return httpx.Response(
            200, json={"items": [NOTIFICATION], "total": 1, "limit": 100, "offset": 0}
        )

    inbox = InboxController(NotificationApi(client(handler)), session())
    assert inbox.unread_count() == 1
    assert inbox.notifications().items[0].title == "You may qualify"


def test_reminders_sent_to_an_agents_farmers_are_listed():
    item = {
        "farmer_id": SCHEME_ID,
        "farmer_name": "Ramesh",
        "title": "Rabi starts soon",
        "status": "UNREAD",
        "created_at": "2026-01-10T09:00:00Z",
    }
    handler = lambda request: httpx.Response(  # noqa: E731
        200, json={"items": [item], "total": 1, "limit": 100, "offset": 0}
    )
    inbox = InboxController(NotificationApi(client(handler)), session())
    assert inbox.reminders().items[0].farmer_name == "Ramesh"


def test_ask_my_field_agent_sends_the_question():
    seen = []

    def handler(request):
        seen.append((request.url.path, request.content))
        return httpx.Response(204)

    inbox = InboxController(NotificationApi(client(handler)), session())
    assert inbox.ask_agent("Which seed is good?").is_saved
    assert seen[0][0] == "/api/v1/notifications/ask-agent" and b"Which seed" in seen[0][1]


def test_an_empty_question_never_reaches_the_gateway():
    calls = []
    inbox = InboxController(NotificationApi(client(lambda r: calls.append(r))), session())
    assert inbox.ask_agent("").error and not calls
