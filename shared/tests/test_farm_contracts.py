from datetime import date, timedelta

import pytest
from khetsetu_shared.contracts.farm import ExpenseCreate, FieldCreate, VoidRequest
from khetsetu_shared.contracts.master import CropCreate, SeasonCreate
from pydantic import ValidationError

EXPENSE = {"category": "SEED", "item": "Seed", "amount": "10.50", "date": date.today()}
CROP = {
    "name": "Rice",
    "family": "Cereal",
    "suitable_seasons": ["KHARIF"],
    "suitable_soils": ["CLAY"],
    "water_need": "HIGH",
    "duration_days": 120,
}


def test_valid_expense_keeps_exact_amount():
    assert str(ExpenseCreate(**EXPENSE).amount) == "10.50"


@pytest.mark.parametrize(
    "change",
    [
        {"amount": "0"},
        {"amount": "1.234"},
        {"quantity": "2"},
        {"unit": "kg"},
        {"quantity": "0", "unit": "kg"},
        {"date": date.today() + timedelta(days=1)},
        {"item": ""},
    ],
)
def test_invalid_expense_is_rejected(change):
    with pytest.raises(ValidationError):
        ExpenseCreate(**{**EXPENSE, **change})


def test_field_area_must_be_positive():
    with pytest.raises(ValidationError):
        FieldCreate(name="A", area_acres="0", soil="LOAMY", irrigation="CANAL")


def test_void_reason_is_required():
    with pytest.raises(ValidationError):
        VoidRequest(reason="x")


@pytest.mark.parametrize(
    "change", [{"suitable_seasons": []}, {"suitable_soils": []}, {"duration_days": 0}]
)
def test_invalid_crop_is_rejected(change):
    with pytest.raises(ValidationError):
        CropCreate(**{**CROP, **change})


def test_season_must_end_after_it_starts():
    with pytest.raises(ValidationError):
        SeasonCreate(
            name="RABI", year=2026, start_date=date(2026, 11, 1), end_date=date(2026, 11, 1)
        )
