"""Admin actions: field agents, assignments and master data."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.master import CropCreate, CropRead, SeasonCreate, SeasonRead
from khetsetu_shared.contracts.people import AgentCreate, AgentRead, FarmerAssign, FarmerRead

from app.clients.farm_api import FarmApi
from app.controllers.base_controller import SessionController
from app.controllers.outcome import Outcome, run_save


class AdminController(SessionController[FarmApi]):
    """Maintains agents, assignments, crops and the season calendar."""

    def list_agents(self) -> Page[AgentRead]:
        """List field agents."""
        return self._api.list_agents(self._token())

    def list_farmers(self) -> Page[FarmerRead]:
        """List every farmer."""
        return self._api.list_farmers(self._token())

    def create_agent(self, values: dict) -> Outcome:
        """Create a field agent."""
        return run_save(lambda: self._api.create_agent(self._token(), AgentCreate(**values)))

    def assign_farmer(self, farmer_id: UUID, agent_id: UUID) -> Outcome:
        """Assign or reassign a farmer to an agent."""
        data = FarmerAssign(agent_id=agent_id)
        return run_save(lambda: self._api.assign_farmer(self._token(), farmer_id, data))

    def list_crops(self) -> Page[CropRead]:
        """List crops."""
        return self._api.list_crops(self._token())

    def create_crop(self, values: dict) -> Outcome:
        """Add a crop."""
        return run_save(lambda: self._api.create_crop(self._token(), CropCreate(**values)))

    def void_crop(self, crop_id: UUID, reason: str) -> Outcome:
        """Void a crop."""
        return run_save(lambda: self._api.void_crop(self._token(), crop_id, reason))

    def list_seasons(self) -> Page[SeasonRead]:
        """List the season calendar."""
        return self._api.list_seasons(self._token())

    def create_season(self, values: dict) -> Outcome:
        """Add a season."""
        return run_save(lambda: self._api.create_season(self._token(), SeasonCreate(**values)))

    def void_season(self, season_id: UUID, reason: str) -> Outcome:
        """Void a calendar entry."""
        return run_save(lambda: self._api.void_season(self._token(), season_id, reason))
