from datetime import UTC, datetime
from uuid import uuid4

import pytest
from app.container import GatewayContainer
from app.core.token_codec import TokenCodec
from app.main import create_app
from app.services.auth_service import AuthService
from fastapi.testclient import TestClient
from khetsetu_shared.contracts.common import Actor, Page, Role
from khetsetu_shared.contracts.farm import ExpenseRead, FieldRead
from khetsetu_shared.errors import ConfirmationRequiredError

from tests.conftest import build_settings

ADMIN = Actor(id=uuid4(), role=Role.ADMIN)
AGENT = Actor(id=uuid4(), role=Role.AGENT)
FARMER = Actor(id=uuid4(), role=Role.FARMER)
FARMER_ID = uuid4()
FIELD_BODY = {
    "name": "North plot",
    "area_acres": "2.5",
    "soil": "LOAMY",
    "irrigation": "WELL",
}
EXPENSE_BODY = {
    "category": "SEED",
    "amount": "500",
    "date": "2026-01-10",
    "item": "Wheat seed",
}


class FakeFarmClient:
    def __init__(self) -> None:
        self.voided = []

    async def create_field(self, actor, farmer_id, data):
        return FieldRead(
            id=uuid4(),
            farmer_id=farmer_id,
            created_at=datetime.now(UTC),
            **data.model_dump(),
        )

    async def list_fields(self, actor, farmer_id, page):
        return Page[FieldRead](items=[], total=0, limit=page.limit, offset=page.offset)

    async def void_field(self, actor, field_id, request):
        self.voided.append((field_id, request.reason))

    async def create_expense(self, actor, farmer_id, data):
        raise ConfirmationRequiredError("Possible duplicate expense")

    async def list_expenses(self, actor, farmer_id, page):
        return Page[ExpenseRead](items=[], total=0, limit=page.limit, offset=page.offset)

    async def create_crop(self, actor, data):
        raise AssertionError("not reached")

    async def list_crops(self, actor, page):
        return Page[ExpenseRead](items=[], total=0, limit=page.limit, offset=page.offset)


@pytest.fixture
def codec():
    return TokenCodec("s" * 32, 3600)


@pytest.fixture
def fake():
    return FakeFarmClient()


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
        chat=fake,
    )
    app = create_app(build_settings(max_page_size=50), container)
    return TestClient(app, raise_server_exceptions=False)


def headers(codec, actor):
    return {"Authorization": f"Bearer {codec.issue(actor)}"}


def test_agent_creates_a_field(client, codec):
    response = client.post(
        f"/api/v1/farmers/{FARMER_ID}/fields", json=FIELD_BODY, headers=headers(codec, AGENT)
    )
    assert response.status_code == 201
    assert response.json()["name"] == "North plot"


@pytest.mark.parametrize("actor", [ADMIN, FARMER])
def test_only_agents_write_farm_data(client, codec, actor):
    response = client.post(
        f"/api/v1/farmers/{FARMER_ID}/fields", json=FIELD_BODY, headers=headers(codec, actor)
    )
    assert response.status_code == 403


@pytest.mark.parametrize("actor", [ADMIN, AGENT, FARMER])
def test_any_role_may_ask_to_read_fields(client, codec, actor):
    response = client.get(f"/api/v1/farmers/{FARMER_ID}/fields", headers=headers(codec, actor))
    assert response.status_code == 200


def test_void_returns_no_content(client, codec, fake):
    field_id = uuid4()
    response = client.post(
        f"/api/v1/fields/{field_id}/void",
        json={"reason": "Entered by mistake"},
        headers=headers(codec, AGENT),
    )
    assert response.status_code == 204
    assert fake.voided == [(field_id, "Entered by mistake")]


def test_void_needs_a_reason(client, codec):
    response = client.post(
        f"/api/v1/fields/{uuid4()}/void", json={"reason": ""}, headers=headers(codec, AGENT)
    )
    assert response.status_code == 422


def test_confirmation_required_is_409_with_its_code(client, codec):
    response = client.post(
        f"/api/v1/farmers/{FARMER_ID}/expenses",
        json=EXPENSE_BODY,
        headers=headers(codec, AGENT),
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFIRMATION_REQUIRED"


def test_master_data_is_written_by_admin_only(client, codec):
    body = {
        "name": "Wheat",
        "family": "Grass",
        "suitable_seasons": ["RABI"],
        "suitable_soils": ["LOAMY"],
        "water_need": "MEDIUM",
        "duration_days": 120,
    }
    assert client.post("/api/v1/crops", json=body, headers=headers(codec, AGENT)).status_code == 403


def test_master_data_is_not_listed_for_farmers(client, codec):
    assert client.get("/api/v1/crops", headers=headers(codec, FARMER)).status_code == 403
    assert client.get("/api/v1/crops", headers=headers(codec, AGENT)).status_code == 200


def test_page_size_is_capped_on_new_lists(client, codec):
    response = client.get(
        f"/api/v1/farmers/{FARMER_ID}/expenses?limit=51", headers=headers(codec, AGENT)
    )
    assert response.status_code == 422
