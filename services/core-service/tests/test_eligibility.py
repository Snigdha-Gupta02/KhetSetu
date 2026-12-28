from decimal import Decimal

from app.domain.eligibility import FarmerFacts, evaluate
from khetsetu_shared.contracts.common import Gender, MatchResult, SocialCategory
from khetsetu_shared.contracts.scheme import SchemeRules

FARMER = FarmerFacts(
    state="Uttar Pradesh",
    land_acres=Decimal("3.5"),
    crops=frozenset({"wheat"}),
    category=SocialCategory.OBC,
    gender=Gender.MALE,
    age=42,
    annual_income=Decimal("90000"),
)


def rules(**changes) -> SchemeRules:
    return SchemeRules(**changes)


def test_a_scheme_without_restrictions_is_eligible():
    assert evaluate(rules(), FARMER).result == MatchResult.ELIGIBLE


def test_every_rule_that_holds_is_eligible_with_a_reason_each():
    verdict = evaluate(
        rules(
            states=["Uttar Pradesh"],
            min_land="1",
            max_land="5",
            crops=["Wheat"],
            categories=["OBC", "SC"],
            genders=["MALE"],
            min_age=18,
            max_age=60,
            max_income="100000",
        ),
        FARMER,
    )
    assert verdict.result == MatchResult.ELIGIBLE
    assert len(verdict.reasons) == 7
    assert verdict.missing_fields == []


def test_a_failed_rule_is_not_eligible_and_says_why():
    verdict = evaluate(rules(max_land="2", states=["Bihar"]), FARMER)
    assert verdict.result == MatchResult.NOT_ELIGIBLE
    assert any("above the maximum 2" in reason for reason in verdict.reasons)
    assert any("Uttar Pradesh is not one of Bihar" in reason for reason in verdict.reasons)


def test_unknown_income_is_maybe_and_names_the_missing_detail():
    farmer = FarmerFacts(**{**FARMER.__dict__, "annual_income": None})
    verdict = evaluate(rules(max_income="100000"), farmer)
    assert (verdict.result, verdict.missing_fields) == (MatchResult.MAYBE, ["annual_income"])


def test_no_recorded_crops_is_maybe():
    farmer = FarmerFacts(**{**FARMER.__dict__, "crops": frozenset()})
    verdict = evaluate(rules(crops=["Wheat"]), farmer)
    assert (verdict.result, verdict.missing_fields) == (MatchResult.MAYBE, ["crops"])


def test_a_failed_rule_beats_a_missing_detail():
    farmer = FarmerFacts(**{**FARMER.__dict__, "annual_income": None})
    verdict = evaluate(rules(max_income="100000", genders=["FEMALE"]), farmer)
    assert verdict.result == MatchResult.NOT_ELIGIBLE


def test_crops_not_grown_are_not_eligible():
    assert evaluate(rules(crops=["Rice"]), FARMER).result == MatchResult.NOT_ELIGIBLE


def test_age_and_land_limits_are_inclusive():
    verdict = evaluate(rules(min_age=42, max_age=42, min_land="3.5", max_land="3.5"), FARMER)
    assert verdict.result == MatchResult.ELIGIBLE
