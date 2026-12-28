"""Agent screen: a farmer's profile, land and records in plain words."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st
from khetsetu_shared.contracts.farm import CycleRead, ExpenseRead, FieldRead
from khetsetu_shared.contracts.income import IncomeRead
from khetsetu_shared.contracts.people import FarmerRead

from app.controllers.agent_controller import AgentController
from app.controllers.money_controller import MoneyController
from app.views import record_rows
from app.views.correction_form import Correctable, render_correction
from app.views.form_helpers import load_page, pick


@dataclass(frozen=True)
class FarmerRecords:
    """Everything recorded for one farmer, with the names needed to describe it."""

    fields: list[FieldRead]
    cycles: list[CycleRead]
    expenses: list[ExpenseRead]
    incomes: list[IncomeRead]
    crop_names: dict

    @property
    def field_names(self) -> dict:
        """Field names by id."""
        return {field.id: field.name for field in self.fields}


def render_records_view(controller: AgentController, money: MoneyController) -> None:
    """Show a farmer's profile, land, fields, crop cycles, expenses and incomes."""
    st.header("My farmers")
    farmer = pick(
        "Farmer", load_page(controller.list_farmers), lambda item: f"{item.name} ({item.phone})"
    )
    if farmer is None:
        st.info("No farmers assigned to you yet")
        return
    records = load_records(controller, money, farmer)
    render_profile(farmer, records.fields)
    render_tables(records)
    render_correction(corrections(controller, money, records))


def load_records(
    controller: AgentController, money: MoneyController, farmer: FarmerRead
) -> FarmerRecords:
    """Fetch the farmer's records; the screen stops with a message on failure."""
    fields = load_page(lambda: controller.list_fields(farmer.id))
    cycles = [
        cycle
        for field in fields
        for cycle in load_page(lambda field=field: controller.list_cycles(field.id))
    ]
    return FarmerRecords(
        fields=fields,
        cycles=cycles,
        expenses=load_page(lambda: controller.list_expenses(farmer.id)),
        incomes=load_page(lambda: money.list_incomes(farmer.id)),
        crop_names={crop.id: crop.name for crop in load_page(controller.list_crops)},
    )


def render_profile(farmer: FarmerRead, fields: list[FieldRead]) -> None:
    """Show the profile and how much of the farmer's land is recorded as fields."""
    st.dataframe([record_rows.farmer_row(farmer)], hide_index=True)
    recorded = record_rows.land_recorded(fields)
    total, in_fields, remaining = st.columns(3)
    total.metric("Total land (acres)", record_rows.acres(farmer.total_land_acres))
    in_fields.metric("Recorded as fields", record_rows.acres(recorded))
    left = max(farmer.total_land_acres - recorded, 0)
    remaining.metric("Not recorded yet", record_rows.acres(left))


def render_tables(records: FarmerRecords) -> None:
    """Show the records in tabs."""
    fields_tab, cycles_tab, expenses_tab, incomes_tab = st.tabs(
        ["Fields", "Crop cycles", "Expenses", "Incomes"]
    )
    names = records.field_names
    with fields_tab:
        show_rows(record_rows.field_rows(records.fields), "No fields recorded")
    with cycles_tab:
        rows = record_rows.cycle_rows(records.cycles, names, records.crop_names)
        show_rows(rows, "No crop cycles recorded")
    with expenses_tab:
        show_rows(record_rows.expense_rows(records.expenses, names), "No expenses recorded")
    with incomes_tab:
        rows = record_rows.income_rows(records.incomes, records.crop_names)
        show_rows(rows, "No incomes recorded")


def show_rows(rows: list[dict], empty_message: str) -> None:
    """Show rows as a table, or a message when there are none."""
    if rows:
        st.dataframe(rows, hide_index=True)
    else:
        st.info(empty_message)


def corrections(
    controller: AgentController, money: MoneyController, records: FarmerRecords
) -> dict[str, Correctable]:
    """List what can be cancelled, by kind of record."""
    return {
        "Field": Correctable(
            records.fields,
            lambda field: field.name,
            lambda field, why: controller.void_field(field.id, why),
        ),
        "Crop cycle": Correctable(
            records.cycles,
            lambda cycle: _describe_cycle(cycle, records),
            lambda cycle, why: controller.void_cycle(cycle.id, why),
        ),
        "Expense": Correctable(
            records.expenses,
            lambda expense: f"{expense.date}  {expense.item}  ₹{expense.amount:.2f}",
            lambda expense, why: controller.void_expense(expense.id, why),
        ),
        "Income": Correctable(
            records.incomes,
            lambda income: f"{income.date}  {record_rows.label(income.type)}  ₹{income.amount:.2f}",
            lambda income, why: money.void_income(income.id, why),
        ),
    }


def _describe_cycle(cycle: CycleRead, records: FarmerRecords) -> str:
    crop = records.crop_names.get(cycle.crop_id, record_rows.NOT_GIVEN)
    field = records.field_names.get(cycle.field_id, record_rows.NOT_GIVEN)
    return f"{crop} on {field}, {record_rows.label(cycle.season)} {cycle.year}"
