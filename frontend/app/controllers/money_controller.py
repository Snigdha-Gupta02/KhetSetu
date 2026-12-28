"""Income and balance sheet actions."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import GeneralCostMode, Page, Season
from khetsetu_shared.contracts.income import IncomeCreate, IncomeRead
from khetsetu_shared.contracts.report import BalanceReport, GeneralCostSetting

from app.clients.money_api import MoneyApi
from app.controllers.base_controller import SessionController
from app.controllers.outcome import Outcome, run_save


class MoneyController(SessionController[MoneyApi]):
    """Records incomes, shows the balance sheet and keeps the general cost setting."""

    def list_incomes(self, farmer_id: UUID) -> Page[IncomeRead]:
        """List a farmer's incomes."""
        return self._api.list_incomes(self._token(), farmer_id)

    def create_income(self, farmer_id: UUID, values: dict) -> Outcome:
        """Record an income."""
        return run_save(
            lambda: self._api.create_income(self._token(), farmer_id, IncomeCreate(**values))
        )

    def void_income(self, income_id: UUID, reason: str) -> Outcome:
        """Void an income."""
        return run_save(lambda: self._api.void_income(self._token(), income_id, reason))

    def balance_sheet(
        self, farmer_id: UUID, season: Season | None, year: int | None
    ) -> BalanceReport:
        """Fetch a farmer's profit and loss."""
        return self._api.balance_sheet(self._token(), farmer_id, season, year)

    def my_balance_sheet(self) -> BalanceReport:
        """Fetch the logged-in farmer's own profit and loss."""
        return self._api.my_balance_sheet(self._token())

    def general_cost_mode(self) -> GeneralCostMode:
        """Return how general costs are shown."""
        return self._api.get_general_cost(self._token()).mode

    def set_general_cost_mode(self, mode: GeneralCostMode) -> Outcome:
        """Change how general costs are shown."""
        return run_save(
            lambda: self._api.set_general_cost(self._token(), GeneralCostSetting(mode=mode))
        )
