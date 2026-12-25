from decimal import Decimal

import pytest
from app.domain.money import split_amount, to_money


@pytest.mark.parametrize(
    ("value", "expected"),
    [("1.005", "1.01"), ("1.004", "1.00"), ("2.675", "2.68"), ("0", "0.00")],
)
def test_money_rounds_half_up_to_paise(value, expected):
    assert str(to_money(Decimal(value))) == expected


def test_split_adds_up_exactly_when_it_does_not_divide_evenly():
    parts = split_amount(Decimal("100.00"), [Decimal(1), Decimal(1), Decimal(1)])
    assert parts == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert sum(parts) == Decimal("100.00")


def test_split_follows_the_weights():
    parts = split_amount(Decimal("900.00"), [Decimal("1.5"), Decimal("0.5")])
    assert parts == [Decimal("675.00"), Decimal("225.00")]


@pytest.mark.parametrize(
    "weights", [[Decimal("0.01"), Decimal("7.33"), Decimal("3.1")], [Decimal(2)] * 7]
)
def test_split_never_loses_a_paisa(weights):
    amount = Decimal("1234.57")
    assert sum(split_amount(amount, weights)) == amount


def test_zero_weights_split_equally():
    assert split_amount(Decimal("10.00"), [Decimal(0), Decimal(0)]) == [Decimal("5.00")] * 2
