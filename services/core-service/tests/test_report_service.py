from datetime import date
from decimal import Decimal

import pytest
from khetsetu_shared.contracts.common import GeneralCostMode, PageRequest, ProfitResult, Season
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.report import GeneralCostSetting
from khetsetu_shared.errors import NotFoundError, PermissionDeniedError

from tests.farm_world import cycle_body, expense_body, field_body, income_body

REASON = VoidRequest(reason="wrong entry")


async def seed(world):
    fields, cycles = world.container.fields, world.container.cycles
    north = await fields.create_field(world.agent, world.farmer.id, field_body(area_acres="2.00"))
    south = await fields.create_field(
        world.agent, world.farmer.id, field_body(name="South Field", area_acres="1.00")
    )
    wheat = await cycles.create_cycle(
        world.agent, north.id, cycle_body(world.crop_id, area_acres="2.00")
    )
    rabi_south = await cycles.create_cycle(
        world.agent, south.id, cycle_body(world.crop_id, season="KHARIF", area_acres="1.00")
    )
    expenses, incomes = world.container.expenses, world.container.incomes
    await expenses.create_expense(
        world.agent,
        world.farmer.id,
        expense_body(amount="1000.00", cycle_id=wheat.id, field_id=north.id),
    )
    await expenses.create_expense(
        world.agent, world.farmer.id, expense_body(amount="300.00", date=date(2026, 1, 2))
    )
    await incomes.create_income(
        world.agent,
        world.farmer.id,
        income_body(
            type="SALE", amount=None, quantity="10", unit="q", price="500", cycle_id=wheat.id
        ),
    )
    return wheat, rabi_south


async def report(world, actor=None, **filters):
    return await world.container.reports.balance_sheet(
        actor or world.agent, world.farmer.id, filters.get("season"), filters.get("year")
    )


async def test_report_adds_up_from_the_records(world):
    await seed(world)
    result = await report(world)
    assert (result.total_expense, result.total_income, result.profit) == (
        Decimal("1300.00"),
        Decimal("5000.00"),
        Decimal("3700.00"),
    )
    assert result.result == ProfitResult.PROFIT
    assert (result.general_cost, result.best_crop.label) == (Decimal("300.00"), "Wheat")


async def test_voided_records_are_ignored(world):
    await seed(world)
    listed = await world.container.expenses.list_expenses(
        world.agent, world.farmer.id, PageRequest()
    )
    general = next(item for item in listed.items if item.field_id is None)
    await world.container.expenses.void_expense(world.agent, general.id, REASON)
    assert (await report(world)).total_expense == Decimal("1000.00")


async def test_season_filter_matches_the_unfiltered_numbers_for_that_season(world):
    await seed(world)
    rabi = await report(world, season=Season.RABI)
    assert (rabi.total_expense, rabi.total_income, rabi.general_cost) == (
        Decimal("1000.00"),
        Decimal("5000.00"),
        Decimal("0"),
    )
    assert [line.label for line in rabi.by_season] == ["RABI 2026"]


async def test_admin_can_split_general_costs_by_field_area(world):
    await seed(world)
    setting = GeneralCostSetting(mode=GeneralCostMode.SPLIT_BY_AREA)
    await world.container.settings.set_general_cost(world.admin, setting)
    result = await report(world)
    assert (result.general_cost, result.total_expense) == (Decimal("0"), Decimal("1300.00"))
    assert sum(line.expense for line in result.by_field) == Decimal("1300.00")


async def test_only_admin_changes_the_setting_and_staff_read_it(world):
    setting = GeneralCostSetting(mode=GeneralCostMode.SPLIT_BY_AREA)
    with pytest.raises(PermissionDeniedError):
        await world.container.settings.set_general_cost(world.agent, setting)
    assert (
        await world.container.settings.get_general_cost(world.agent)
    ).mode == GeneralCostMode.GENERAL
    with pytest.raises(PermissionDeniedError):
        await world.container.settings.get_general_cost(world.farmer)


async def test_farmer_sees_their_own_report_but_other_agents_do_not(world):
    await seed(world)
    assert (await report(world, actor=world.farmer)).total_income == Decimal("5000.00")
    with pytest.raises(NotFoundError):
        await report(world, actor=world.other_agent)
