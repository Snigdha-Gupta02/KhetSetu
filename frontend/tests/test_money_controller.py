import httpx
from app.clients.api_client import ApiClient
from app.clients.money_api import MoneyApi
from app.controllers.money_controller import MoneyController
from app.controllers.report_export import report_to_csv
from app.core.session_manager import SessionManager
from khetsetu_shared.contracts.auth import TokenResponse
from khetsetu_shared.contracts.common import GeneralCostMode, Role
from khetsetu_shared.contracts.report import BalanceReport

FARMER_ID = "6f1c1e2e-1c1c-4c1c-8c1c-1c1c1c1c1c1c"
LINE = {
    "id": None,
    "label": "Wheat",
    "expense": "400.00",
    "income": "1000.00",
    "profit": "600.00",
    "result": "PROFIT",
}
REPORT = {
    "farmer_id": FARMER_ID,
    "season": None,
    "year": None,
    "general_cost_mode": "GENERAL",
    "total_expense": "400.00",
    "total_income": "1000.00",
    "profit": "600.00",
    "result": "PROFIT",
    "by_crop": [LINE],
    "by_field": [],
    "by_season": [],
    "general_cost": "0.00",
    "unassigned_income": "0.00",
    "best_crop": LINE,
    "worst_crop": LINE,
}
SALE = {
    "type": "SALE",
    "crop_id": FARMER_ID,
    "quantity": 10,
    "unit": "kg",
    "price": 5,
    "date": "2026-01-10",
}


def build(handler):
    client = httpx.Client(base_url="http://gw.test", transport=httpx.MockTransport(handler))
    session = SessionManager({})
    session.store_login(
        TokenResponse(access_token="tok", token_type="bearer", expires_in=60, role=Role.FARMER)
    )
    return MoneyController(MoneyApi(ApiClient(client)), session)


def test_balance_sheet_is_read_from_the_gateway():
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path.endswith("/auth/me"):
            return httpx.Response(200, json={"id": FARMER_ID, "role": "FARMER"})
        return httpx.Response(200, json=REPORT)

    report = build(handler).my_balance_sheet()
    assert report.best_crop.label == "Wheat"
    assert f"/api/v1/farmers/{FARMER_ID}/balance-sheet" in seen


def test_invalid_income_never_reaches_the_gateway():
    calls = []
    outcome = build(lambda request: calls.append(request)).create_income(
        FARMER_ID, {**SALE, "amount": 99}
    )
    assert outcome.error and not calls


def test_general_cost_mode_round_trips():
    controller = build(lambda _: httpx.Response(200, json={"mode": "SPLIT_BY_AREA"}))
    assert controller.general_cost_mode() == GeneralCostMode.SPLIT_BY_AREA


def test_csv_has_a_row_per_crop():
    text = report_to_csv(BalanceReport.model_validate(REPORT))
    assert "Wheat" in text and "600.00" in text
