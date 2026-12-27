from decimal import Decimal
from uuid import uuid4

import pytest
from app.domain.profit import BalanceCalculator, CycleInfo, FieldInfo, MoneyEntry, Period
from khetsetu_shared.contracts.common import GeneralCostMode, ProfitResult, Season

FARMER = uuid4()
WHEAT, RICE = uuid4(), uuid4()
NAMES = {WHEAT: "Wheat", RICE: "Rice"}
NORTH = FieldInfo(uuid4(), "North", Decimal("3.00"))
SOUTH = FieldInfo(uuid4(), "South", Decimal("1.00"))
WHEAT_CYCLE = CycleInfo(uuid4(), NORTH.id, WHEAT, Season.RABI, 2026, Decimal("2.00"))
RICE_CYCLE = CycleInfo(uuid4(), SOUTH.id, RICE, Season.KHARIF, 2026, Decimal("1.00"))


def money(value: str) -> Decimal:
    return Decimal(value)


def calculator(mode=GeneralCostMode.GENERAL, cycles=(WHEAT_CYCLE, RICE_CYCLE)):
    return BalanceCalculator([NORTH, SOUTH], cycles, NAMES, mode)


def build(expenses, incomes, mode=GeneralCostMode.GENERAL, **filters):
    return calculator(mode).build(FARMER, expenses, incomes, Period(**filters))


def line(lines, label):
    return next(item for item in lines if item.label == label)


def test_profit_by_crop_field_season_and_overall_agree():
    report = build(
        [
            MoneyEntry(money("1000.00"), cycle_id=WHEAT_CYCLE.id),
            MoneyEntry(money("400.00"), cycle_id=RICE_CYCLE.id),
        ],
        [
            MoneyEntry(money("3000.00"), cycle_id=WHEAT_CYCLE.id),
            MoneyEntry(money("100.00"), cycle_id=RICE_CYCLE.id),
        ],
    )
    assert (report.total_expense, report.total_income, report.profit) == (
        money("1400.00"),
        money("3100.00"),
        money("1700.00"),
    )
    assert line(report.by_crop, "Wheat").profit == money("2000.00")
    assert line(report.by_crop, "Rice").profit == money("-300.00")
    assert line(report.by_field, "North").profit == money("2000.00")
    assert {item.label for item in report.by_season} == {"RABI 2026", "KHARIF 2026"}
    for lines in (report.by_crop, report.by_field, report.by_season):
        assert sum(item.profit for item in lines) == report.profit


def test_best_and_worst_crop_and_green_or_red():
    report = build(
        [
            MoneyEntry(money("1000.00"), cycle_id=WHEAT_CYCLE.id),
            MoneyEntry(money("400.00"), cycle_id=RICE_CYCLE.id),
        ],
        [MoneyEntry(money("3000.00"), cycle_id=WHEAT_CYCLE.id)],
    )
    assert (report.best_crop.label, report.best_crop.result) == ("Wheat", ProfitResult.PROFIT)
    assert (report.worst_crop.label, report.worst_crop.result) == ("Rice", ProfitResult.LOSS)


def test_no_activity_gives_an_empty_break_even_report():
    report = build([], [])
    assert (report.profit, report.result, report.best_crop, report.by_crop) == (
        0,
        ProfitResult.BREAK_EVEN,
        None,
        [],
    )


def test_expense_on_a_field_is_split_over_its_cycles_by_area():
    second = CycleInfo(uuid4(), NORTH.id, RICE, Season.KHARIF, 2026, Decimal("1.00"))
    report = calculator(cycles=(WHEAT_CYCLE, second)).build(
        FARMER, [MoneyEntry(money("300.00"), field_id=NORTH.id)], []
    )
    assert line(report.by_crop, "Wheat").expense == money("200.00")
    assert line(report.by_crop, "Rice").expense == money("100.00")


def test_expense_on_a_field_without_cycles_counts_for_the_field_and_as_general_cost():
    report = calculator(cycles=()).build(
        FARMER, [MoneyEntry(money("50.00"), field_id=NORTH.id)], []
    )
    assert line(report.by_field, "North").expense == money("50.00")
    assert (report.general_cost, report.by_crop) == (money("50.00"), [])


def test_general_cost_stays_separate_by_default():
    report = build([MoneyEntry(money("90.00"))], [])
    assert (report.general_cost, report.total_expense, report.by_crop) == (
        money("90.00"),
        money("90.00"),
        [],
    )


def test_general_cost_can_be_split_by_field_area():
    report = build([MoneyEntry(money("400.00"))], [], GeneralCostMode.SPLIT_BY_AREA)
    assert report.general_cost == 0
    assert line(report.by_field, "North").expense == money("300.00")
    assert line(report.by_field, "South").expense == money("100.00")
    assert report.total_expense == money("400.00")
    assert sum(item.expense for item in report.by_crop) == money("400.00")


def test_income_with_only_a_crop_counts_for_the_crop_and_subsidy_is_unassigned():
    report = build(
        [],
        [MoneyEntry(money("500.00"), crop_id=WHEAT), MoneyEntry(money("200.00"))],
    )
    assert line(report.by_crop, "Wheat").income == money("500.00")
    assert (report.unassigned_income, report.total_income) == (money("200.00"), money("700.00"))
    assert report.by_field == []


def test_season_filter_keeps_only_that_season():
    report = build(
        [
            MoneyEntry(money("1000.00"), cycle_id=WHEAT_CYCLE.id),
            MoneyEntry(money("400.00"), cycle_id=RICE_CYCLE.id),
            MoneyEntry(money("90.00")),
        ],
        [
            MoneyEntry(money("3000.00"), cycle_id=WHEAT_CYCLE.id),
            MoneyEntry(money("100.00"), cycle_id=RICE_CYCLE.id),
        ],
        season=Season.RABI,
    )
    assert [item.label for item in report.by_crop] == ["Wheat"]
    assert (report.total_expense, report.total_income, report.general_cost) == (
        money("1000.00"),
        money("3000.00"),
        0,
    )


def test_year_filter_excludes_other_years():
    old = CycleInfo(uuid4(), NORTH.id, WHEAT, Season.RABI, 2025, Decimal("1.00"))
    report = BalanceCalculator([NORTH], [old, WHEAT_CYCLE], NAMES, GeneralCostMode.GENERAL).build(
        FARMER,
        [
            MoneyEntry(money("10.00"), cycle_id=old.id),
            MoneyEntry(money("20.00"), cycle_id=WHEAT_CYCLE.id),
        ],
        [],
        Period(year=2026),
    )
    assert report.total_expense == money("20.00")


@pytest.mark.parametrize("amount", ["0.01", "100.00", "33333.33"])
def test_splitting_never_changes_the_total(amount):
    report = build([MoneyEntry(money(amount))], [], GeneralCostMode.SPLIT_BY_AREA)
    assert sum(item.expense for item in report.by_field) == money(amount) == report.total_expense
