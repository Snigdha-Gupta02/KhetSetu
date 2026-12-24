import pytest
from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.errors import (
    ConfirmationRequiredError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)

from tests.farm_world import expense_body, field_body

REASON = VoidRequest(reason="entered by mistake")


async def test_agent_records_and_lists_a_field(world):
    fields = world.container.fields
    created = await fields.create_field(world.agent, world.farmer.id, field_body())
    page = await fields.list_fields(world.agent, world.farmer.id, PageRequest())
    assert [f.id for f in page.items] == [created.id]
    assert created.farmer_id == world.farmer.id


async def test_duplicate_name_is_a_conflict(world):
    fields = world.container.fields
    await fields.create_field(world.agent, world.farmer.id, field_body())
    with pytest.raises(ConflictError):
        await fields.create_field(world.agent, world.farmer.id, field_body())


async def test_areas_over_total_land_need_confirmation(world):
    fields = world.container.fields
    await fields.create_field(world.agent, world.farmer.id, field_body(area_acres="3.00"))
    second = field_body(name="South Field", area_acres="1.00")
    with pytest.raises(ConfirmationRequiredError, match="4.00 acres"):
        await fields.create_field(world.agent, world.farmer.id, second)
    page = await fields.list_fields(world.agent, world.farmer.id, PageRequest())
    assert page.total == 1
    confirmed = second.model_copy(update={"acknowledge_warnings": True})
    await fields.create_field(world.agent, world.farmer.id, confirmed)
    page = await fields.list_fields(world.agent, world.farmer.id, PageRequest())
    assert page.total == 2


async def test_only_the_assigned_agent_may_record(world):
    fields = world.container.fields
    with pytest.raises(NotFoundError):
        await fields.create_field(world.other_agent, world.farmer.id, field_body())
    with pytest.raises(PermissionDeniedError):
        await fields.create_field(world.admin, world.farmer.id, field_body())
    with pytest.raises(PermissionDeniedError):
        await fields.create_field(world.farmer, world.farmer.id, field_body())


async def test_farmer_and_admin_can_read_but_other_agent_cannot(world):
    fields = world.container.fields
    await fields.create_field(world.agent, world.farmer.id, field_body())
    for reader in (world.farmer, world.admin):
        assert (await fields.list_fields(reader, world.farmer.id, PageRequest())).total == 1
    with pytest.raises(NotFoundError):
        await fields.list_fields(world.other_agent, world.farmer.id, PageRequest())


async def test_voided_field_disappears_and_its_name_can_be_reused(world):
    fields = world.container.fields
    created = await fields.create_field(world.agent, world.farmer.id, field_body())
    await fields.void_field(world.agent, created.id, REASON)
    assert (await fields.list_fields(world.agent, world.farmer.id, PageRequest())).total == 0
    await fields.create_field(world.agent, world.farmer.id, field_body())


async def test_void_needs_ownership_and_unused_field(world):
    fields = world.container.fields
    created = await fields.create_field(world.agent, world.farmer.id, field_body())
    with pytest.raises(NotFoundError):
        await fields.void_field(world.other_agent, created.id, REASON)
    await world.container.expenses.create_expense(
        world.agent, world.farmer.id, expense_body(field_id=created.id)
    )
    with pytest.raises(ConflictError):
        await fields.void_field(world.agent, created.id, REASON)


async def test_page_size_cap_is_enforced(world):
    with pytest.raises(ValidationAppError):
        await world.container.fields.list_fields(
            world.agent, world.farmer.id, PageRequest(limit=101)
        )
