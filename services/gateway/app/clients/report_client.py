"""Balance sheet and setting calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Season
from khetsetu_shared.contracts.report import BalanceReport, GeneralCostSetting
from khetsetu_shared.service_http import ServiceHttp

GENERAL_COST_PATH = "/settings/general-cost"


class ReportClient:
    """Reads the balance sheet and the general cost setting."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def balance_sheet(
        self, actor: Actor, farmer_id: UUID, season: Season | None, year: int | None
    ) -> BalanceReport:
        """Fetch the profit and loss of a farmer."""
        params = {
            key: value
            for key, value in {"season": season and season.value, "year": year}.items()
            if value is not None
        }
        path = f"/farmers/{farmer_id}/balance-sheet"
        payload = await self._core_http.send("GET", path, actor=actor, params=params)
        return BalanceReport.model_validate(payload)

    async def get_general_cost(self, actor: Actor) -> GeneralCostSetting:
        """Read how general costs are shown."""
        payload = await self._core_http.send("GET", GENERAL_COST_PATH, actor=actor)
        return GeneralCostSetting.model_validate(payload)

    async def set_general_cost(
        self, actor: Actor, setting: GeneralCostSetting
    ) -> GeneralCostSetting:
        """Change how general costs are shown."""
        payload = await self._core_http.send("PUT", GENERAL_COST_PATH, actor=actor, body=setting)
        return GeneralCostSetting.model_validate(payload)
