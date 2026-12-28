"""Field agent calls to the core service."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.people import AgentCreate, AgentRead
from khetsetu_shared.service_http import ServiceHttp


class AgentClient:
    """Creates and lists field agents on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_agent(self, actor: Actor, new_agent: AgentCreate) -> AgentRead:
        """Create a field agent."""
        payload = await self._core_http.send("POST", "/agents", actor=actor, body=new_agent)
        return AgentRead.model_validate(payload)

    async def list_agents(self, actor: Actor, page: PageRequest) -> Page[AgentRead]:
        """List field agents."""
        payload = await self._core_http.send(
            "GET", "/agents", actor=actor, params=page.model_dump()
        )
        return Page[AgentRead].model_validate(payload)
