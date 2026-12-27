from app.domain.season_plan import (
    TASK_ADD_LEGUME,
    TASK_CHECK_IRRIGATION,
    TASK_SAVE_WATER,
    CropInfo,
    FieldInfo,
    PastCycle,
    build_plan,
    last_cycle,
)
from khetsetu_shared.contracts.common import IrrigationSource, Season, SoilType, WaterNeed


def crop(name, family="Cereal", seasons=("RABI",), soils=("LOAMY",), water=WaterNeed.MEDIUM):
    return CropInfo(name, family, frozenset(seasons), frozenset(soils), water)


def field(name="North", irrigation=IrrigationSource.CANAL, past=()):
    return FieldInfo(name, SoilType.LOAMY, irrigation, past)


FIELD = field()
CROPS = [
    crop("Wheat"),
    crop("Gram", "Legume", water=WaterNeed.LOW),
    crop("Paddy", seasons=("KHARIF",)),
    crop("Cotton", soils=("BLACK",)),
]


def test_only_crops_for_the_season_and_soil_are_suggested():
    plan = build_plan(FIELD, Season.RABI, CROPS)
    assert sorted(plan.crops) == ["Gram", "Wheat"]


def test_a_legume_is_ranked_first_after_a_cereal_but_nothing_is_excluded():
    after_cereal = [PastCycle("Paddy", "Cereal", Season.KHARIF, 2026)]
    plan = build_plan(field(past=after_cereal), Season.RABI, CROPS)
    assert plan.crops == ["Gram", "Wheat"]
    assert TASK_ADD_LEGUME in plan.tasks
    assert plan.last_crop == "Paddy"


def test_without_a_past_cereal_there_is_no_rotation_advice():
    plan = build_plan(FIELD, Season.RABI, CROPS)
    assert TASK_ADD_LEGUME not in plan.tasks and plan.last_crop is None


def test_a_rainfed_field_prefers_crops_that_need_little_water():
    thirsty = [crop("Rice", water=WaterNeed.HIGH), crop("Millet", water=WaterNeed.LOW)]
    rainfed = field("Dry", IrrigationSource.RAINFED)
    plan = build_plan(rainfed, Season.RABI, thirsty)
    assert plan.crops == ["Millet", "Rice"] and TASK_SAVE_WATER in plan.tasks


def test_an_irrigated_field_checks_its_water_source():
    assert TASK_CHECK_IRRIGATION in build_plan(FIELD, Season.RABI, CROPS).tasks


def test_at_most_three_crops_and_a_plan_even_when_nothing_fits():
    many = [crop(f"Crop{i}") for i in range(6)]
    assert len(build_plan(FIELD, Season.RABI, many).crops) == 3
    empty = build_plan(FIELD, Season.ZAID, CROPS)
    assert empty.crops == [] and empty.tasks


def test_the_last_cycle_is_the_latest_year_then_season():
    cycles = [
        PastCycle("A", "Cereal", Season.RABI, 2025),
        PastCycle("B", "Cereal", Season.KHARIF, 2026),
        PastCycle("C", "Cereal", Season.ZAID, 2026),
    ]
    assert last_cycle(cycles).crop_name == "C"
