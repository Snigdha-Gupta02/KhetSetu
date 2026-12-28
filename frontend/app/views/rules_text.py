"""Eligibility rules written as plain sentences."""

from __future__ import annotations

from khetsetu_shared.contracts.scheme import SchemeRules

NO_RESTRICTION = "No restriction was set, so every farmer can match."


def describe_rules(rules: SchemeRules) -> list[str]:
    """Return one readable line per rule that is set."""
    lines = [
        _list_line("Open to farmers in", rules.states),
        _range_line("Land", "acres", rules.min_land, rules.max_land),
        _list_line("Crops", rules.crops),
        _list_line("Social category", [item.value.title() for item in rules.categories]),
        _list_line("Gender", [item.value.title() for item in rules.genders]),
        _range_line("Age", "years", rules.min_age, rules.max_age),
        f"Yearly income up to ₹{rules.max_income:,.0f}" if rules.max_income is not None else "",
        _list_line("Documents needed", rules.documents),
        f"Benefit: {rules.benefit}" if rules.benefit else "",
    ]
    return [line for line in lines if line]


def _list_line(title: str, values: list[str]) -> str:
    return f"{title}: {', '.join(values)}" if values else ""


def _range_line(title: str, unit: str, low: object, high: object) -> str:
    if low is not None and high is not None:
        return f"{title}: {low} to {high} {unit}"
    if high is not None:
        return f"{title}: up to {high} {unit}"
    if low is not None:
        return f"{title}: at least {low} {unit}"
    return ""
