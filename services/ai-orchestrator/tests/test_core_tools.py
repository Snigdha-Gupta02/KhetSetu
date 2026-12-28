from uuid import uuid4

import httpx
from app.tools.core_tools import CoreTools
from khetsetu_shared.contracts.common import Source
from khetsetu_shared.contracts.farm import FieldCreate
from khetsetu_shared.headers import ACTOR_SOURCE_HEADER
from khetsetu_shared.service_http import ServiceHttp

from tests.fakes import AGENT, START


def build_tools(handler) -> CoreTools:
    client = httpx.AsyncClient(base_url="http://core.test", transport=httpx.MockTransport(handler))
    return CoreTools(ServiceHttp(client, "key", "Core service"))


def farmer_json(index):
    return {
        "id": str(uuid4()),
        "name": f"F{index}",
        "phone": "9876543210",
        "village": "v",
        "district": "d",
        "state": "s",
        "language": "EN",
        "age": 30,
        "gender": "MALE",
        "social_category": "GENERAL",
        "land_ownership": "OWNED",
        "total_land_acres": "1.00",
        "annual_income": None,
        "agent_id": str(AGENT.id),
        "created_at": START.isoformat(),
    }


async def test_every_call_is_marked_as_chat_and_all_pages_are_read():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.headers[ACTOR_SOURCE_HEADER], dict(request.url.params)))
        offset = int(request.url.params["offset"])
        items = [farmer_json(offset + i) for i in range(100 if offset == 0 else 20)]
        return httpx.Response(
            200, json={"items": items, "total": 120, "limit": 100, "offset": offset}
        )

    farmers = await build_tools(handler).list_farmers(AGENT)
    assert len(farmers) == 120
    assert {source for source, _ in seen} == {Source.CHAT.value}
    assert [params["offset"] for _, params in seen] == ["0", "100"]


async def test_creating_posts_the_body_and_reads_the_record():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        return httpx.Response(
            201,
            json={
                "id": str(uuid4()),
                "farmer_id": str(uuid4()),
                "name": "East",
                "area_acres": "2.00",
                "soil": "CLAY",
                "irrigation": "WELL",
                "created_at": START.isoformat(),
            },
        )

    body = FieldCreate(name="East", area_acres="2", soil="CLAY", irrigation="WELL")
    created = await build_tools(handler).create_field(AGENT, uuid4(), body)
    assert created.name == "East"
