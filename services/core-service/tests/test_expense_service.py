import pytest
from app.models import AuditEntry
from khetsetu_shared.contracts.common import PageRequest, Source
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.errors import (
    ConfirmationRequiredError,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)
from sqlalchemy import select

from tests.farm_world import cycle_body, expense_body, field_body

REASON = VoidRequest(reason="wrong amount")


async def test_agent_records_expense_exactly_as_entered(world):
    created = await world.container.expenses.create_expense(
        world.agent, world.farmer.id, expense_body()
    )
    assert str(created.amount) == "1350.00"
    assert (str(created.quantity), created.unit) == ("50.000", "kg")
    assert created.field_id is None


async def test_duplicate_expense_needs_confirmation(world):
    expenses = world.container.expenses
    await expenses.create_expense(world.agent, world.farmer.id, expense_body())
    with pytest.raises(ConfirmationRequiredError):
        await expenses.create_expense(world.agent, world.farmer.id, expense_body())
    confirmed = expense_body(acknowledge_warnings=True)
    await expenses.create_expense(world.agent, world.farmer.id, confirmed)
    assert (await expenses.list_expenses(world.agent, world.farmer.id, PageRequest())).total == 2


async def test_different_amount_is_not_a_duplicate(world):
    expenses = world.container.expenses
    await expenses.create_expense(world.agent, world.farmer.id, expense_body())
    await expenses.create_expense(world.agent, world.farmer.id, expense_body(amount="1351.00"))


async def test_field_and_cycle_must_belong_to_the_farmer_and_match(world):
    fields = world.container.fields
    field = await fields.create_field(world.agent, world.farmer.id, field_body())
    other_field = await fields.create_field(
        world.agent, world.farmer.id, field_body(name="South Field", area_acres="1.00")
    )
    cycle = await world.container.cycles.create_cycle(
        world.agent, field.id, cycle_body(world.crop_id)
    )
    expenses = world.container.expenses
    await expenses.create_expense(
        world.agent, world.farmer.id, expense_body(field_id=field.id, cycle_id=cycle.id)
    )
    with pytest.raises(ValidationAppError):
        await expenses.create_expense(
            world.agent,
            world.farmer.id,
            expense_body(amount="5.00", field_id=other_field.id, cycle_id=cycle.id),
        )


async def test_unknown_field_is_not_found(world):
    from uuid import uuid4

    with pytest.raises(NotFoundError):
        await world.container.expenses.create_expense(
            world.agent, world.farmer.id, expense_body(field_id=uuid4())
        )


async def test_only_the_assigned_agent_may_record_or_void(world):
    expenses = world.container.expenses
    with pytest.raises(NotFoundError):
        await expenses.create_expense(world.other_agent, world.farmer.id, expense_body())
    with pytest.raises(PermissionDeniedError):
        await expenses.create_expense(world.admin, world.farmer.id, expense_body())
    created = await expenses.create_expense(world.agent, world.farmer.id, expense_body())
    with pytest.raises(NotFoundError):
        await expenses.void_expense(world.other_agent, created.id, REASON)
    with pytest.raises(PermissionDeniedError):
        await expenses.void_expense(world.admin, created.id, REASON)


async def test_voided_expense_is_not_listed_and_is_kept_in_the_database(world, database):
    from sqlalchemy import text

    expenses = world.container.expenses
    created = await expenses.create_expense(world.agent, world.farmer.id, expense_body())
    await expenses.void_expense(world.agent, created.id, REASON)
    assert (await expenses.list_expenses(world.agent, world.farmer.id, PageRequest())).total == 0
    async with database.session() as session:
        row = (await session.execute(text("SELECT void_reason FROM core.expenses"))).one()
    assert row.void_reason == "wrong amount"


async def test_voided_expense_no_longer_counts_as_duplicate(world):
    expenses = world.container.expenses
    created = await expenses.create_expense(world.agent, world.farmer.id, expense_body())
    await expenses.void_expense(world.agent, created.id, REASON)
    await expenses.create_expense(world.agent, world.farmer.id, expense_body())


@pytest.mark.parametrize("source", list(Source))
async def test_creation_is_audited_with_its_source(world, database, source):
    actor = world.agent.model_copy(update={"source": source})
    created = await world.container.expenses.create_expense(actor, world.farmer.id, expense_body())
    async with database.session() as session:
        rows = (await session.execute(select(AuditEntry))).scalars().all()
    assert [(row.entity_id, row.source, row.actor_id) for row in rows] == [
        (created.id, source, actor.id)
    ]
