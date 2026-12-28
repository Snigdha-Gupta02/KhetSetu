"""Typed calls for incomes, the balance sheet and its setting."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Page, Season
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.income import IncomeCreate, IncomeRead
from khetsetu_shared.contracts.report import BalanceReport, GeneralCostSetting

from app.clients.api_client import ApiClient
from app.clients.farm_api import PAGE_LIMIT

FARMERS = "/api/v1/farmers"
GENERAL_COST = "/api/v1/settings/general-cost"


class MoneyApi:
    """Gateway resources about money."""

    def __init__(self, api_client: ApiClient) -> None:
        """Use the shared gateway client."""
        self._api = api_client

    def create_income(self, token: str, farmer_id: UUID, data: IncomeCreate) -> IncomeRead:
        """Record an income."""
        body = data.model_dump(mode="json", exclude_none=True)
        payload = self._api.call(
            "POST", f"{FARMERS}/{farmer_id}/incomes", body=body, access_token=token
        )
        return IncomeRead.model_validate(payload)

    def list_incomes(self, token: str, farmer_id: UUID) -> Page[IncomeRead]:
        """List a farmer's incomes."""
        payload = self._api.call(
            "GET",
            f"{FARMERS}/{farmer_id}/incomes",
            params={"limit": PAGE_LIMIT},
            access_token=token,
        )
        return Page[IncomeRead].model_validate(payload)

    def void_income(self, token: str, income_id: UUID, reason: str) -> None:
        """Void an income."""
        body = VoidRequest(reason=reason).model_dump()
        self._api.call("POST", f"/api/v1/incomes/{income_id}/void", body=body, access_token=token)

    def balance_sheet(
        self, token: str, farmer_id: UUID, season: Season | None, year: int | None
    ) -> BalanceReport:
        """Fetch a farmer's profit and loss."""
        params = {
            key: value
            for key, value in {"season": season and season.value, "year": year}.items()
            if value is not None
        }
        payload = self._api.call(
            "GET", f"{FARMERS}/{farmer_id}/balance-sheet", params=params, access_token=token
        )
        return BalanceReport.model_validate(payload)

    def my_balance_sheet(self, token: str) -> BalanceReport:
        """Fetch the logged-in farmer's own profit and loss."""
        actor = self._api.fetch_current_actor(token)
        return self.balance_sheet(token, actor.id, None, None)

    def get_general_cost(self, token: str) -> GeneralCostSetting:
        """Read how general costs are shown."""
        payload = self._api.call("GET", GENERAL_COST, access_token=token)
        return GeneralCostSetting.model_validate(payload)

    def set_general_cost(self, token: str, setting: GeneralCostSetting) -> GeneralCostSetting:
        """Change how general costs are shown."""
        payload = self._api.call(
            "PUT", GENERAL_COST, body=setting.model_dump(mode="json"), access_token=token
        )
        return GeneralCostSetting.model_validate(payload)
