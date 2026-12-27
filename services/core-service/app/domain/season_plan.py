"""Builds the plan for a field before a season: suggested crops and preparation (RMD-3)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from khetsetu_shared.contracts.common import IrrigationSource, Season, SoilType, WaterNeed

MAX_SUGGESTIONS = 3
LEGUME_FAMILIES = frozenset({"legume", "pulse"})
CEREAL_FAMILY = "cereal"
SEASON_ORDER = {Season.KHARIF: 0, Season.RABI: 1, Season.ZAID: 2}

TASK_PREPARE_SOIL = "prepare_soil"
TASK_TEST_SOIL = "test_soil"
TASK_ARRANGE_SEED = "arrange_seed"
TASK_SAVE_WATER = "save_water"
TASK_CHECK_IRRIGATION = "check_irrigation"
TASK_ADD_LEGUME = "add_legume"
RAINFED_WATER_NEEDS = (WaterNeed.LOW, WaterNeed.MEDIUM)


@dataclass(frozen=True)
class CropInfo:
    """A crop from the master list."""

    name: str
    family: str
    seasons: frozenset[str]
    soils: frozenset[str]
    water_need: WaterNeed


@dataclass(frozen=True)
class PastCycle:
    """A crop cycle already recorded on the field."""

    crop_name: str
    family: str
    season: Season
    year: int


@dataclass(frozen=True)
class FieldInfo:
    """What the plan needs to know about a field."""

    name: str
    soil: SoilType
    irrigation: IrrigationSource
    past: Sequence[PastCycle]


@dataclass(frozen=True)
class SeasonPlan:
    """Advice for one field: crops to consider and tasks to do first."""

    crops: list[str]
    tasks: list[str]
    last_crop: str | None


def last_cycle(cycles: Sequence[PastCycle]) -> PastCycle | None:
    """Return the most recent cycle by year and season."""
    return max(cycles, key=lambda c: (c.year, SEASON_ORDER[c.season]), default=None)


def build_plan(field: FieldInfo, season: Season, crops: Sequence[CropInfo]) -> SeasonPlan:
    """Suggest crops that suit the season and soil, and the work to do before sowing.

    A legume after a cereal and a crop that fits rain-fed water are only ranked higher; they
    never exclude a crop.
    """
    last = last_cycle(field.past)
    suitable = [c for c in crops if season.value in c.seasons and field.soil.value in c.soils]
    ranked = sorted(suitable, key=lambda crop: _rank(crop, field, last))
    tasks = _tasks(field)
    if _follows_cereal(last) and any(_is_legume(crop) for crop in ranked):
        tasks.append(TASK_ADD_LEGUME)
    return SeasonPlan([c.name for c in ranked[:MAX_SUGGESTIONS]], tasks, last and last.crop_name)


def _follows_cereal(last: PastCycle | None) -> bool:
    return last is not None and last.family.lower() == CEREAL_FAMILY


def _is_legume(crop: CropInfo) -> bool:
    return crop.family.lower() in LEGUME_FAMILIES


def _rank(crop: CropInfo, field: FieldInfo, last: PastCycle | None) -> tuple[int, int, str]:
    rotation = 0 if _follows_cereal(last) and _is_legume(crop) else 1
    rainfed_misfit = int(
        field.irrigation == IrrigationSource.RAINFED and crop.water_need not in RAINFED_WATER_NEEDS
    )
    return rotation, rainfed_misfit, crop.name


def _tasks(field: FieldInfo) -> list[str]:
    tasks = [TASK_PREPARE_SOIL, TASK_TEST_SOIL, TASK_ARRANGE_SEED]
    if field.irrigation == IrrigationSource.RAINFED:
        tasks.append(TASK_SAVE_WATER)
    else:
        tasks.append(TASK_CHECK_IRRIGATION)
    return tasks
