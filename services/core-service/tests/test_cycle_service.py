from uuid import uuid4

import pytest
from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.errors import ConflictError, NotFoundError, ValidationAppError

from tests.farm_world import cycle_body, expense_body, field_body

REASON = VoidRequest(reason="entered by mistake")


async def make_field(world):
    return await world.container.fields.create_field(world.agent, world.farmer.id, field_body())


async def test_agent_records_and_lists_a_cycle(world):
    field = await make_field(world)
    cycles = world.container.cycles
    created = await cycles.create_cycle(world.agent, field.id, cycle_body(world.crop_id))
    page = await cycles.list_cycles(world.farmer, field.id, PageRequest())
    assert [c.id for c in page.items] == [created.id]
    assert created.status == "ACTIVE"


async def test_unknown_crop_is_not_found(world):
    field = await make_field(world)
    with pytest.raises(NotFoundError):
        await world.container.cycles.create_cycle(world.agent, field.id, cycle_body(uuid4()))


async def test_cycle_area_cannot_exceed_field_area(world):
    field = await make_field(world)
    body = cycle_body(world.crop_id, area_acres="1.51")
    with pytest.raises(ValidationAppError):
        await world.container.cycles.create_cycle(world.agent, field.id, body)


async def test_other_agent_cannot_record_or_list(world):
    field = await make_field(world)
    with pytest.raises(NotFoundError):
        await world.container.cycles.create_cycle(
            world.other_agent, field.id, cycle_body(world.crop_id)
        )
    with pytest.raises(NotFoundError):
        await world.container.cycles.list_cycles(world.other_agent, field.id, PageRequest())


async def test_void_removes_cycle_but_not_while_expenses_use_it(world):
    field = await make_field(world)
    cycles = world.container.cycles
    created = await cycles.create_cycle(world.agent, field.id, cycle_body(world.crop_id))
    expense = await world.container.expenses.create_expense(
        world.agent, world.farmer.id, expense_body(cycle_id=created.id)
    )
    with pytest.raises(ConflictError):
        await cycles.void_cycle(world.agent, created.id, REASON)
    await world.container.expenses.void_expense(world.agent, expense.id, REASON)
    await cycles.void_cycle(world.agent, created.id, REASON)
    assert (await cycles.list_cycles(world.agent, field.id, PageRequest())).total == 0
