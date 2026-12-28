"""Readable table rows for one farmer's records, with names instead of ids."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from enum import Enum
from uuid import UUID

from khetsetu_shared.contracts.farm import CycleRead, ExpenseRead, FieldRead
from khetsetu_shared.contracts.income import IncomeRead
from khetsetu_shared.contracts.people import FarmerRead

NOT_GIVEN = "-"
SHORT_CODE_LENGTH = 3


def label(value: Enum) -> str:
    """Return an enum value as plain words; short codes such as OBC stay in capitals."""
    words = value.value.replace("_", " ")
    return words if len(words) <= SHORT_CODE_LENGTH else words.capitalize()


def acres(value: Decimal) -> str:
    """Write an area with two decimals."""
    return f"{value:.2f}"


def land_recorded(fields: Iterable[FieldRead]) -> Decimal:
    """Add up the area of the fields."""
    return sum((field.area_acres for field in fields), Decimal(0))


def farmer_row(farmer: FarmerRead) -> dict[str, str | int]:
    """Describe the farmer's profile in one row."""
    return {
        "Name": farmer.name,
        "Phone": farmer.phone,
        "Village": farmer.village,
        "District": farmer.district,
        "State": farmer.state,
        "Age": farmer.age,
        "Gender": label(farmer.gender),
        "Category": label(farmer.social_category),
        "Land ownership": label(farmer.land_ownership),
    }


def field_rows(fields: Iterable[FieldRead]) -> list[dict[str, str]]:
    """Describe each field."""
    return [
        {
            "Field": field.name,
            "Area (acres)": acres(field.area_acres),
            "Soil": label(field.soil),
            "Irrigation": label(field.irrigation),
        }
        for field in fields
    ]


def cycle_rows(
    cycles: Iterable[CycleRead], field_names: dict[UUID, str], crop_names: dict[UUID, str]
) -> list[dict[str, str | int]]:
    """Describe each crop cycle by field and crop name."""
    return [
        {
            "Field": field_names.get(cycle.field_id, NOT_GIVEN),
            "Crop": crop_names.get(cycle.crop_id, NOT_GIVEN),
            "Season": label(cycle.season),
            "Year": cycle.year,
            "Sown on": cycle.sowing_date.isoformat(),
            "Area (acres)": acres(cycle.area_acres),
            "Status": label(cycle.status),
        }
        for cycle in cycles
    ]


def expense_rows(
    expenses: Iterable[ExpenseRead], field_names: dict[UUID, str]
) -> list[dict[str, str]]:
    """Describe each expense by field name."""
    return [
        {
            "Date": expense.date.isoformat(),
            "Field": field_names.get(expense.field_id, NOT_GIVEN),
            "Category": label(expense.category),
            "Item": expense.item,
            "Quantity": _quantity(expense.quantity, expense.unit),
            "Amount (₹)": f"{expense.amount:.2f}",
        }
        for expense in expenses
    ]


def income_rows(incomes: Iterable[IncomeRead], crop_names: dict[UUID, str]) -> list[dict[str, str]]:
    """Describe each income by crop name."""
    return [
        {
            "Date": income.date.isoformat(),
            "Type": label(income.type),
            "Crop": crop_names.get(income.crop_id, NOT_GIVEN),
            "Quantity": _quantity(income.quantity, income.unit),
            "Buyer": income.buyer or NOT_GIVEN,
            "Amount (₹)": f"{income.amount:.2f}",
        }
        for income in incomes
    ]


def _quantity(quantity: Decimal | None, unit: str | None) -> str:
    if quantity is None:
        return NOT_GIVEN
    return f"{quantity.normalize():f} {unit or ''}".strip()
