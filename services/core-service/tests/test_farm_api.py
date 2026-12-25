from datetime import date, timedelta

import httpx
import pytest
from app.main import create_app
from khetsetu_shared.headers import ACTOR_ID_HEADER, ACTOR_ROLE_HEADER, INTERNAL_KEY_HEADER

from tests.conftest import build_settings

FIELD = {"name": "North Field", "area_acres": "1.50", "soil": "LOAMY", "irrigation": "CANAL"}
EXPENSE = {
    "category": "SEED",
    "item": "Wheat seed",
    "quantity": "20",
    "unit": "kg",
    "amount": "900.00",
    "date": date.today().isoformat(),
}


def headers(actor) -> dict[str, str]:
    return {
        INTERNAL_KEY_HEADER: "test-key",
        ACTOR_ID_HEADER: str(actor.id),
        ACTOR_ROLE_HEADER: actor.role.value,
    }


@pytest.fixture
async def api(world):
    app = create_app(build_settings(), world.container)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://t"
    ) as client:
        yield client


async def test_field_flow_with_confirmation_and_void(api, world):
    path = f"/internal/v1/farmers/{world.farmer.id}/fields"
    big = {**FIELD, "area_acres": "4.00"}
    refused = await api.post(path, json=big, headers=headers(world.agent))
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    saved = await api.post(
        path, json={**big, "acknowledge_warnings": True}, headers=headers(world.agent)
    )
    assert saved.status_code == 201
    listed = await api.get(path, headers=headers(world.farmer))
    assert listed.json()["total"] == 1
    voided = await api.post(
        f"/internal/v1/fields/{saved.json()['id']}/void",
        json={"reason": "wrong plot"},
        headers=headers(world.agent),
    )
    assert voided.status_code == 204
    assert (await api.get(path, headers=headers(world.agent))).json()["total"] == 0


async def test_void_needs_a_reason(api, world):
    created = await api.post(
        f"/internal/v1/farmers/{world.farmer.id}/fields", json=FIELD, headers=headers(world.agent)
    )
    response = await api.post(
        f"/internal/v1/fields/{created.json()['id']}/void",
        json={"reason": ""},
        headers=headers(world.agent),
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"amount": "0"},
        {"amount": "-5"},
        {"quantity": "5", "unit": None},
        {"date": (date.today() + timedelta(days=1)).isoformat()},
        {"category": "GOLD"},
    ],
)
async def test_invalid_expenses_are_rejected(api, world, change):
    response = await api.post(
        f"/internal/v1/farmers/{world.farmer.id}/expenses",
        json={**EXPENSE, **change},
        headers=headers(world.agent),
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


async def test_expense_flow_with_duplicate_warning(api, world):
    path = f"/internal/v1/farmers/{world.farmer.id}/expenses"
    first = await api.post(path, json=EXPENSE, headers=headers(world.agent))
    assert first.status_code == 201
    assert first.json()["amount"] == "900.00"
    again = await api.post(path, json=EXPENSE, headers=headers(world.agent))
    assert again.status_code == 409
    forced = await api.post(
        path, json={**EXPENSE, "acknowledge_warnings": True}, headers=headers(world.agent)
    )
    assert forced.status_code == 201
    assert (await api.get(path, headers=headers(world.agent))).json()["total"] == 2


async def test_other_agent_and_missing_identity_are_refused(api, world):
    path = f"/internal/v1/farmers/{world.farmer.id}/expenses"
    other = await api.post(path, json=EXPENSE, headers=headers(world.other_agent))
    assert other.status_code == 404
    anonymous = await api.get(path, headers={INTERNAL_KEY_HEADER: "test-key"})
    assert anonymous.status_code == 401


async def test_cycle_and_master_data_routes(api, world):
    field = await api.post(
        f"/internal/v1/farmers/{world.farmer.id}/fields", json=FIELD, headers=headers(world.agent)
    )
    cycle_body = {
        "crop_id": str(world.crop_id),
        "season": "RABI",
        "year": 2026,
        "sowing_date": "2026-11-10",
        "area_acres": "1.00",
    }
    cycle = await api.post(
        f"/internal/v1/fields/{field.json()['id']}/cycles",
        json=cycle_body,
        headers=headers(world.agent),
    )
    assert cycle.status_code == 201
    crops = await api.get("/internal/v1/crops", headers=headers(world.agent))
    assert crops.json()["items"][0]["name"] == "Wheat"
    denied = await api.post(
        "/internal/v1/crops",
        json={
            "name": "Rice",
            "family": "Cereal",
            "suitable_seasons": ["KHARIF"],
            "suitable_soils": ["CLAY"],
            "water_need": "HIGH",
            "duration_days": 130,
        },
        headers=headers(world.agent),
    )
    assert denied.status_code == 403
    bad_season = await api.post(
        "/internal/v1/season-calendar",
        json={"name": "RABI", "year": 2026, "start_date": "2026-11-01", "end_date": "2026-10-01"},
        headers=headers(world.admin),
    )
    assert bad_season.status_code == 422


async def test_income_report_and_setting_routes(api, world):
    base = f"/internal/v1/farmers/{world.farmer.id}"
    sale = {
        "type": "SALE",
        "crop_id": str(world.crop_id),
        "quantity": "10",
        "unit": "q",
        "price": "100.50",
        "date": date.today().isoformat(),
    }
    created = await api.post(f"{base}/incomes", json=sale, headers=headers(world.agent))
    assert (created.status_code, created.json()["amount"]) == (201, "1005.00")
    report = await api.get(
        f"{base}/balance-sheet", params={"season": "RABI"}, headers=headers(world.farmer)
    )
    assert report.status_code == 200
    unfiltered = await api.get(f"{base}/balance-sheet", headers=headers(world.farmer))
    assert unfiltered.json()["by_crop"][0]["label"] == "Wheat"
    assert unfiltered.json()["total_income"] == "1005.00"
    refused = await api.put(
        "/internal/v1/settings/general-cost",
        json={"mode": "SPLIT_BY_AREA"},
        headers=headers(world.agent),
    )
    assert refused.status_code == 403
    changed = await api.put(
        "/internal/v1/settings/general-cost",
        json={"mode": "SPLIT_BY_AREA"},
        headers=headers(world.admin),
    )
    assert changed.json() == {"mode": "SPLIT_BY_AREA"}


async def test_invalid_income_is_rejected(api, world):
    bad = {"type": "SALE", "date": date.today().isoformat()}
    response = await api.post(
        f"/internal/v1/farmers/{world.farmer.id}/incomes", json=bad, headers=headers(world.agent)
    )
    assert response.status_code == 422
