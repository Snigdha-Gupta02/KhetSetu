from datetime import date
from uuid import uuid4

import pytest
from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.master import CropCreate, SeasonCreate
from khetsetu_shared.errors import ConflictError, NotFoundError, PermissionDeniedError

REASON = VoidRequest(reason="wrong entry")
RICE = CropCreate(
    name="Rice",
    family="Cereal",
    suitable_seasons=["KHARIF"],
    suitable_soils=["CLAY"],
    water_need="HIGH",
    duration_days=130,
)
KHARIF = SeasonCreate(
    name="KHARIF", year=2026, start_date=date(2026, 6, 15), end_date=date(2026, 10, 31)
)


async def test_admin_adds_crop_and_agent_can_read_it(world):
    crops = world.container.crops
    created = await crops.create_crop(world.admin, RICE)
    page = await crops.list_crops(world.agent, PageRequest())
    assert created.id in [crop.id for crop in page.items]
    assert created.suitable_seasons == ["KHARIF"]


async def test_duplicate_crop_name_is_a_conflict(world):
    crops = world.container.crops
    await crops.create_crop(world.admin, RICE)
    with pytest.raises(ConflictError):
        await crops.create_crop(world.admin, RICE)


async def test_only_admin_writes_and_farmer_cannot_read(world):
    crops, seasons = world.container.crops, world.container.seasons
    with pytest.raises(PermissionDeniedError):
        await crops.create_crop(world.agent, RICE)
    with pytest.raises(PermissionDeniedError):
        await seasons.create_season(world.agent, KHARIF)
    with pytest.raises(PermissionDeniedError):
        await crops.list_crops(world.farmer, PageRequest())
    with pytest.raises(PermissionDeniedError):
        await seasons.list_seasons(world.farmer, PageRequest())


async def test_voided_crop_leaves_the_list_and_name_is_free_again(world):
    crops = world.container.crops
    created = await crops.create_crop(world.admin, RICE)
    await crops.void_crop(world.admin, created.id, REASON)
    page = await crops.list_crops(world.admin, PageRequest())
    assert created.id not in [crop.id for crop in page.items]
    await crops.create_crop(world.admin, RICE)
    with pytest.raises(NotFoundError):
        await crops.void_crop(world.admin, uuid4(), REASON)


async def test_season_calendar_add_duplicate_and_void(world):
    seasons = world.container.seasons
    created = await seasons.create_season(world.admin, KHARIF)
    with pytest.raises(ConflictError):
        await seasons.create_season(world.admin, KHARIF)
    assert (await seasons.list_seasons(world.agent, PageRequest())).total == 1
    await seasons.void_season(world.admin, created.id, REASON)
    assert (await seasons.list_seasons(world.agent, PageRequest())).total == 0
    await seasons.create_season(world.admin, KHARIF)
