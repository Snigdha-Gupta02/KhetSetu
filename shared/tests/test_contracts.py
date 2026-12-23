import pytest
from khetsetu_shared.contracts.people import FarmerCreate
from pydantic import ValidationError

VALID_FARMER = {
    "name": "Ramesh",
    "phone": "9876543210",
    "pin": "1234",
    "village": "Rampur",
    "district": "Meerut",
    "state": "Uttar Pradesh",
    "language": "HI",
    "age": 42,
    "gender": "MALE",
    "social_category": "OBC",
    "land_ownership": "OWNED",
    "total_land_acres": "3.50",
}


def test_valid_farmer_is_accepted():
    assert FarmerCreate(**VALID_FARMER).annual_income is None


@pytest.mark.parametrize(
    "change",
    [
        {"phone": "12345"},
        {"pin": "12"},
        {"state": "Atlantis"},
        {"age": -1},
        {"total_land_acres": "-2"},
        {"language": "FR"},
    ],
)
def test_invalid_farmer_is_rejected(change):
    with pytest.raises(ValidationError):
        FarmerCreate(**{**VALID_FARMER, **change})
