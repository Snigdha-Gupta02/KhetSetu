import time
from datetime import timedelta

import pytest
from app.core.clock import today_in_india
from app.notifications.templates import NotificationTemplates
from app.repositories.unit_of_work import DatabaseUnitOfWork
from app.services.season_reminder_service import ReminderSchedule, SeasonReminderService
from khetsetu_shared.contracts.common import NotificationType, PageRequest, Season
from khetsetu_shared.contracts.master import SeasonCreate
from khetsetu_shared.contracts.people import FarmerCreate
from khetsetu_shared.errors import PermissionDeniedError

from tests.farm_world import cycle_body, field_body
from tests.farmer_data import PROFILE

PAGE = PageRequest(limit=50)
TODAY = today_in_india()


async def add_season(world, days_from_today, name=Season.RABI, year=2026):
    start = TODAY + timedelta(days=days_from_today)
    return await world.container.seasons.create_season(
        world.admin,
        SeasonCreate(name=name, year=year, start_date=start, end_date=start + timedelta(days=120)),
    )


async def add_field(world, farmer_id=None, name="North Field"):
    return await world.container.fields.create_field(
        world.agent, farmer_id or world.farmer.id, field_body(name=name)
    )


async def inbox(world, actor=None):
    page = await world.container.notifications.list_notifications(actor or world.farmer, PAGE)
    return [n for n in page.items if n.type == NotificationType.SEASON_REMINDER]


def service_on(world, database, day_offset):
    return SeasonReminderService(
        lambda: DatabaseUnitOfWork(database),
        world.container.notifications,
        NotificationTemplates(),
        lambda: TODAY + timedelta(days=day_offset),
        ReminderSchedule(30, 7),
    )


async def test_a_field_starting_in_30_days_gets_one_reminder_in_the_farmers_language(world):
    await add_season(world, 30)
    await add_field(world)
    assert await world.container.daily.run() is not None
    messages = await inbox(world)
    assert len(messages) == 1
    assert "रबी" in messages[0].title and "North Field" in messages[0].body


async def test_running_the_job_again_sends_no_duplicates(world):
    await add_season(world, 20)
    await add_field(world)
    first = await world.container.daily.run()
    second = await world.container.daily.run()
    assert (first.reminders_sent, second.reminders_sent) == (1, 0)
    assert len(await inbox(world)) == 1


async def test_an_english_farmer_gets_english(world):
    english = FarmerCreate(**{**PROFILE.model_dump(), "phone": "9000000001", "language": "EN"})
    farmer = await world.container.farmers.create_farmer(world.agent, english)
    await add_field(world, farmer.id)
    await add_season(world, 10)
    await world.container.daily.run()
    from khetsetu_shared.contracts.common import Actor, Role

    messages = await inbox(world, Actor(id=farmer.id, role=Role.FARMER))
    assert "Rabi season starts" in messages[0].title and "Hello" in messages[0].body


async def test_a_season_far_away_or_already_started_sends_nothing(world):
    await add_season(world, 90, Season.KHARIF)
    await add_season(world, -5, Season.ZAID)
    await add_field(world)
    assert (await world.container.daily.run()).reminders_sent == 0


async def test_a_second_reminder_follows_a_week_before(world, database):
    await add_season(world, 30)
    await add_field(world)
    assert await service_on(world, database, 0).run() == 1
    assert await service_on(world, database, 23).run() == 1
    assert await service_on(world, database, 23).run() == 0
    titles = [m.title for m in await inbox(world)]
    assert len(titles) == 2 and any(t.startswith("याद दिलाना") for t in titles)


async def test_each_field_gets_its_own_reminder(world):
    await add_season(world, 15)
    await add_field(world, name="North Field")
    await add_field(world, name="South Field")
    assert (await world.container.daily.run()).reminders_sent == 2


async def test_the_plan_uses_the_last_crop_and_the_crop_list(world):
    field = await add_field(world)
    await world.container.cycles.create_cycle(
        world.agent, field.id, cycle_body(world.crop_id, season="KHARIF", year=2026)
    )
    await add_season(world, 12)
    await world.container.daily.run()
    body = (await inbox(world))[0].body
    assert "Wheat" in body


async def test_an_agent_sees_reminders_sent_to_their_own_farmers_only(world):
    await add_season(world, 12)
    await add_field(world)
    await world.container.daily.run()
    mine = await world.container.notifications.list_reminders(world.agent, PAGE)
    assert [r.farmer_name for r in mine.items] == ["Ramesh"]
    assert (await world.container.notifications.list_reminders(world.other_agent, PAGE)).total == 0
    assert (await world.container.notifications.list_reminders(world.admin, PAGE)).total == 1
    with pytest.raises(PermissionDeniedError):
        await world.container.notifications.list_reminders(world.farmer, PAGE)


async def test_the_daily_job_also_rechecks_schemes_and_is_quick(world):
    start = time.perf_counter()
    summary = await world.container.daily.run()
    assert (summary.reminders_sent, summary.schemes_rechecked) == (0, 0)
    assert time.perf_counter() - start < 3
