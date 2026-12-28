from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.container import GatewayContainer
from app.core.token_codec import TokenCodec
from app.main import create_app
from app.services.auth_service import AuthService
from fastapi.testclient import TestClient
from khetsetu_shared.contracts.chat import ChatMessageRead
from khetsetu_shared.contracts.common import Actor, Page, Role
from khetsetu_shared.contracts.notification import NotificationRead, ReminderRead, UnreadCount
from khetsetu_shared.contracts.scheme import SchemeRead, SchemeRules

from tests.conftest import build_settings

ADMIN = Actor(id=uuid4(), role=Role.ADMIN)
AGENT = Actor(id=uuid4(), role=Role.AGENT)
FARMER = Actor(id=uuid4(), role=Role.FARMER)
SCHEME_ID = uuid4()
FARMER_ID = uuid4()
SCHEME_BODY = {
    "name": "PM Kisan",
    "level": "CENTRAL",
    "source_text": "Up to 5 acres.",
    "link": "https://example.org/apply",
}
NOW = datetime.now(UTC)


class FakeSchemes:
    def __init__(self) -> None:
        self.calls = []

    async def create_scheme(self, actor, data):
        return SchemeRead(
            id=SCHEME_ID,
            status="DRAFT",
            created_at=NOW,
            **{"state": None, "description": "", "deadline": None, **data.model_dump()},
        )

    async def list_schemes(self, actor, status, page):
        self.calls.append(("list", status))
        return Page[SchemeRead](items=[], total=0, limit=page.limit, offset=page.offset)

    async def save_rules(self, actor, scheme_id, rules):
        return rules

    async def approve(self, actor, scheme_id):
        self.calls.append(("approve", actor.role))
        return SchemeRead(
            id=scheme_id,
            name="x",
            level="CENTRAL",
            state=None,
            description="",
            deadline=None,
            link=None,
            source_text="x",
            status="APPROVED",
            created_at=NOW,
        )

    async def set_response(self, actor, scheme_id, farmer_id, response):
        self.calls.append(("response", response))

    async def refresh_farmer(self, actor, farmer_id):
        self.calls.append(("refresh", farmer_id))

    async def propose(self, actor, scheme_id):
        return SchemeRules(max_land="5")

    async def list_notifications(self, actor, page):
        item = NotificationRead(
            id=uuid4(),
            type="SCHEME_MATCH",
            title="t",
            body="b",
            status="UNREAD",
            created_at=NOW,
            read_at=None,
        )
        return Page[NotificationRead](items=[item], total=1, limit=page.limit, offset=page.offset)

    async def list_reminders(self, actor, page):
        item = ReminderRead(
            farmer_id=FARMER_ID,
            farmer_name="Ramesh",
            title="Season soon",
            status="UNREAD",
            created_at=NOW,
        )
        return Page[ReminderRead](items=[item], total=1, limit=page.limit, offset=page.offset)

    async def ask_agent(self, actor, request):
        self.calls.append(("ask", request.question))

    async def history(self, actor):
        return [ChatMessageRead(role="USER", text="hi", created_at=NOW)]

    async def unread_count(self, actor):
        return UnreadCount(count=3)

    async def open_notification(self, actor, notification_id):
        return NotificationRead(
            id=notification_id,
            type="SCHEME_MATCH",
            title="t",
            body="b",
            status="READ",
            created_at=NOW,
            read_at=NOW,
        )


@pytest.fixture
def codec():
    return TokenCodec("s" * 32, 3600)


@pytest.fixture
def fake():
    return FakeSchemes()


@pytest.fixture
def client(fake, codec):
    container = GatewayContainer(
        token_codec=codec,
        auth=AuthService(fake, codec),
        agents=fake,
        farmers=fake,
        fields=fake,
        cycles=fake,
        expenses=fake,
        crops=fake,
        seasons=fake,
        incomes=fake,
        reports=fake,
        chat=fake,
        schemes=fake,
        notifications=fake,
        scheme_proposals=fake,
    )
    return TestClient(
        create_app(build_settings(max_page_size=50), container), raise_server_exceptions=False
    )


def headers(codec, actor):
    return {"Authorization": f"Bearer {codec.issue(actor)}"}


@pytest.mark.parametrize("actor, expected", [(AGENT, 201), (ADMIN, 201), (FARMER, 403)])
def test_staff_add_schemes_farmers_cannot(client, codec, actor, expected):
    response = client.post("/api/v1/schemes", json=SCHEME_BODY, headers=headers(codec, actor))
    assert response.status_code == expected


def test_a_state_scheme_without_a_state_is_rejected(client, codec):
    body = {**SCHEME_BODY, "level": "STATE"}
    assert (
        client.post("/api/v1/schemes", json=body, headers=headers(codec, AGENT)).status_code == 422
    )


def test_a_scheme_link_must_be_a_web_address(client, codec):
    body = {**SCHEME_BODY, "link": "javascript:alert(1)"}
    assert (
        client.post("/api/v1/schemes", json=body, headers=headers(codec, AGENT)).status_code == 422
    )


@pytest.mark.parametrize("actor, expected", [(ADMIN, 200), (AGENT, 403), (FARMER, 403)])
def test_only_the_admin_approves(client, codec, actor, expected):
    path = f"/api/v1/schemes/{SCHEME_ID}/approve"
    assert client.post(path, headers=headers(codec, actor)).status_code == expected


def test_rules_with_an_unknown_state_are_rejected(client, codec):
    path = f"/api/v1/schemes/{SCHEME_ID}/rules"
    response = client.put(path, json={"states": ["Atlantis"]}, headers=headers(codec, AGENT))
    assert response.status_code == 422


def test_staff_can_ask_for_proposed_rules(client, codec):
    path = f"/api/v1/schemes/{SCHEME_ID}/propose-rules"
    assert client.post(path, headers=headers(codec, AGENT)).json()["max_land"] == "5"
    assert client.post(path, headers=headers(codec, FARMER)).status_code == 403


def test_only_agents_mark_a_scheme_applied(client, codec, fake):
    path = f"/api/v1/schemes/{SCHEME_ID}/matches/{FARMER_ID}/response"
    body = {"response": "APPLIED"}
    assert client.put(path, json=body, headers=headers(codec, AGENT)).status_code == 204
    assert client.put(path, json=body, headers=headers(codec, ADMIN)).status_code == 403
    assert (
        client.put(path, json={"response": "MAYBE"}, headers=headers(codec, AGENT)).status_code
        == 422
    )


@pytest.mark.parametrize("actor", [ADMIN, AGENT, FARMER])
def test_every_role_has_an_inbox(client, codec, actor):
    assert client.get("/api/v1/notifications", headers=headers(codec, actor)).json()["total"] == 1
    assert client.get(
        "/api/v1/notifications/unread-count", headers=headers(codec, actor)
    ).json() == {"count": 3}
    path = f"/api/v1/notifications/{uuid4()}/read"
    assert client.post(path, headers=headers(codec, actor)).json()["status"] == "READ"


def test_the_inbox_needs_a_login(client):
    assert client.get("/api/v1/notifications").status_code == 401


@pytest.mark.parametrize("actor, expected", [(AGENT, 200), (ADMIN, 200), (FARMER, 403)])
def test_staff_see_season_reminders_farmers_do_not(client, codec, actor, expected):
    response = client.get("/api/v1/notifications/reminders", headers=headers(codec, actor))
    assert response.status_code == expected


@pytest.mark.parametrize("actor, expected", [(FARMER, 204), (AGENT, 403), (ADMIN, 403)])
def test_only_farmers_ask_their_field_agent(client, codec, fake, actor, expected):
    body = {"question": "Which seed is good?"}
    response = client.post(
        "/api/v1/notifications/ask-agent", json=body, headers=headers(codec, actor)
    )
    assert response.status_code == expected


def test_an_empty_or_huge_question_is_rejected(client, codec):
    for question in ("", "x" * 501):
        response = client.post(
            "/api/v1/notifications/ask-agent",
            json={"question": question},
            headers=headers(codec, FARMER),
        )
        assert response.status_code == 422


def test_a_person_reads_their_own_chat_history(client, codec):
    response = client.get("/api/v1/chat/history", headers=headers(codec, FARMER))
    assert response.json()[0]["text"] == "hi"
