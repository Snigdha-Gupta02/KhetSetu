from datetime import date
from decimal import Decimal

import pytest
from app.models import AuditEntry
from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.income import IncomeCreate
from khetsetu_shared.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationAppError,
)
from pydantic import ValidationError
from sqlalchemy import select

from tests.farm_world import cycle_body, field_body, income_body

REASON = VoidRequest(reason="wrong entry")
SALE = {
    "type": "SALE",
    "quantity": "20",
    "unit": "quintal",
    "price": "2275.50",
    "buyer": "Mandi",
    "date": date(2026, 4, 2),
}


async def make_cycle(world):
    field = await world.container.fields.create_field(world.agent, world.farmer.id, field_body())
    return await world.container.cycles.create_cycle(
        world.agent, field.id, cycle_body(world.crop_id)
    )


async def test_sale_amount_is_quantity_times_price_by_code(world):
    cycle = await make_cycle(world)
    income = IncomeCreate(**SALE, cycle_id=cycle.id)
    created = await world.container.incomes.create_income(world.agent, world.farmer.id, income)
    assert created.amount == Decimal("45510.00")
    assert created.crop_id == world.crop_id


async def test_subsidy_needs_no_crop(world):
    created = await world.container.incomes.create_income(
        world.agent, world.farmer.id, income_body()
    )
    assert (created.amount, created.crop_id, created.cycle_id) == (Decimal("2000.00"), None, None)


@pytest.mark.parametrize(
    "changes",
    [
        {"type": "SALE", "amount": None},
        {"type": "SALE", "quantity": "1", "unit": "kg", "price": "5", "amount": "5"},
        {"type": "SALE", "quantity": "1", "unit": "kg", "price": "5"},
        {"type": "SUBSIDY", "amount": None},
        {"date": date(2999, 1, 1)},
    ],
)
def test_unacceptable_income_is_rejected(changes):
    with pytest.raises(ValidationError):
        income_body(**changes)


async def test_crop_must_match_the_cycle_and_cycle_must_be_the_farmers(world):
    cycle = await make_cycle(world)
    incomes = world.container.incomes
    with pytest.raises(ValidationAppError):
        other_crop = income_body(cycle_id=cycle.id, crop_id=cycle.field_id)
        await incomes.create_income(world.agent, world.farmer.id, other_crop)
    with pytest.raises(NotFoundError):
        await incomes.create_income(
            world.agent, world.farmer.id, income_body(cycle_id=world.crop_id)
        )


async def test_only_the_assigned_agent_may_write(world):
    incomes = world.container.incomes
    for actor in (world.other_agent, world.admin, world.farmer):
        with pytest.raises((NotFoundError, PermissionDeniedError)):
            await incomes.create_income(actor, world.farmer.id, income_body())


async def test_voided_income_leaves_the_list_and_cycle_void_waits_for_it(world):
    cycle = await make_cycle(world)
    incomes = world.container.incomes
    created = await incomes.create_income(
        world.agent, world.farmer.id, income_body(cycle_id=cycle.id)
    )
    with pytest.raises(ConflictError):
        await world.container.cycles.void_cycle(world.agent, cycle.id, REASON)
    await incomes.void_income(world.agent, created.id, REASON)
    assert (await incomes.list_incomes(world.agent, world.farmer.id, PageRequest())).total == 0
    await world.container.cycles.void_cycle(world.agent, cycle.id, REASON)


async def test_creation_is_audited(world, database):
    created = await world.container.incomes.create_income(
        world.agent, world.farmer.id, income_body()
    )
    async with database.session() as session:
        entries = (await session.execute(select(AuditEntry))).scalars().all()
    assert [(entry.entity, entry.entity_id) for entry in entries] == [("income", created.id)]
