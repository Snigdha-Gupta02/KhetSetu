"""Decides whether a farmer fits a scheme's rules. Plain code, no AI (SCH-4, NFR-1)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from khetsetu_shared.contracts.common import Gender, MatchResult, SocialCategory
from khetsetu_shared.contracts.scheme import SchemeRules

INCOME_FIELD = "annual_income"
CROPS_FIELD = "crops"


@dataclass(frozen=True)
class FarmerFacts:
    """What is known about a farmer; income and crops may be missing."""

    state: str
    land_acres: Decimal
    crops: frozenset[str]
    category: SocialCategory
    gender: Gender
    age: int
    annual_income: Decimal | None


@dataclass(frozen=True)
class Check:
    """The outcome of one rule: passed, failed or unknown, with the reason."""

    passed: bool | None
    reason: str
    missing_field: str | None = None


@dataclass(frozen=True)
class Verdict:
    """The result for one farmer and one scheme, with the reason for each rule."""

    result: MatchResult
    reasons: list[str]
    missing_fields: list[str]


def _state_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if not rules.states:
        return None
    allowed = facts.state in rules.states
    verb = "is" if allowed else "is not"
    return Check(allowed, f"State {facts.state} {verb} one of {', '.join(rules.states)}")


def _land_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if rules.min_land is None and rules.max_land is None:
        return None
    land = facts.land_acres
    if rules.min_land is not None and land < rules.min_land:
        return Check(False, f"Land {land} acres is below the minimum {rules.min_land}")
    if rules.max_land is not None and land > rules.max_land:
        return Check(False, f"Land {land} acres is above the maximum {rules.max_land}")
    return Check(True, f"Land {land} acres is within the limits")


def _crop_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if not rules.crops:
        return None
    if not facts.crops:
        return Check(None, "No crops are recorded for the farmer", CROPS_FIELD)
    wanted = {crop.lower() for crop in rules.crops}
    if facts.crops & wanted:
        return Check(True, "The farmer grows a crop the scheme covers")
    return Check(False, f"None of the farmer's crops is among {', '.join(rules.crops)}")


def _category_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if not rules.categories:
        return None
    allowed = facts.category in rules.categories
    verb = "is" if allowed else "is not"
    return Check(allowed, f"Category {facts.category} {verb} covered")


def _gender_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if not rules.genders:
        return None
    allowed = facts.gender in rules.genders
    verb = "is" if allowed else "is not"
    return Check(allowed, f"Gender {facts.gender} {verb} covered")


def _age_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if rules.min_age is None and rules.max_age is None:
        return None
    if rules.min_age is not None and facts.age < rules.min_age:
        return Check(False, f"Age {facts.age} is below the minimum {rules.min_age}")
    if rules.max_age is not None and facts.age > rules.max_age:
        return Check(False, f"Age {facts.age} is above the maximum {rules.max_age}")
    return Check(True, f"Age {facts.age} is within the limits")


def _income_check(rules: SchemeRules, facts: FarmerFacts) -> Check | None:
    if rules.max_income is None:
        return None
    if facts.annual_income is None:
        return Check(None, "The farmer's annual income is not recorded", INCOME_FIELD)
    if facts.annual_income > rules.max_income:
        return Check(False, f"Income {facts.annual_income} is above the limit {rules.max_income}")
    return Check(True, f"Income {facts.annual_income} is within the limit")


CHECKS: tuple[Callable[[SchemeRules, FarmerFacts], Check | None], ...] = (
    _state_check,
    _land_check,
    _crop_check,
    _category_check,
    _gender_check,
    _age_check,
    _income_check,
)


def evaluate(rules: SchemeRules, facts: FarmerFacts) -> Verdict:
    """Check every rule: any failure is NOT_ELIGIBLE, else any unknown is MAYBE, else ELIGIBLE."""
    checks = [check for rule in CHECKS if (check := rule(rules, facts)) is not None]
    missing = [check.missing_field for check in checks if check.missing_field]
    if any(check.passed is False for check in checks):
        result = MatchResult.NOT_ELIGIBLE
    elif missing:
        result = MatchResult.MAYBE
    else:
        result = MatchResult.ELIGIBLE
    return Verdict(result, [check.reason for check in checks], missing)
