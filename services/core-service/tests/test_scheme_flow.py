from datetime import date, timedelta

import pytest
from app.notifications.channels import NotificationChannel
from app.notifications.pending import PendingNotice
from app.notifications.templates import Text
from app.services.notification_service import NotificationService
from khetsetu_shared.contracts.common import (
    MatchResponse,
    MatchResult,
    NotificationStatus,
    NotificationType,
    PageRequest,
    SchemeStatus,
)
from khetsetu_shared.contracts.scheme import SchemeCreate, SchemeRules
from khetsetu_shared.errors import ConflictError, NotFoundError, PermissionDeniedError

from tests.farm_world import field_body

PAGE = PageRequest(limit=50)
FUTURE = date.today() + timedelta(days=60)
PAST = date.today() - timedelta(days=1)


def scheme_body(**changes) -> SchemeCreate:
    values = {
        "name": "PM Kisan",
        "level": "CENTRAL",
        "deadline": FUTURE,
        "link": "https://example.org/apply",
        "source_text": "Farmers with up to 5 acres get support.",
    }
    return SchemeCreate(**{**values, **changes})


async def live_scheme(world, rules: SchemeRules, **changes):
    scheme = await world.container.schemes.create_scheme(world.agent, scheme_body(**changes))
    await world.container.schemes.save_rules(world.agent, scheme.id, rules)
    return scheme


async def inbox(world, actor):
    return (await world.container.notifications.list_notifications(actor, PAGE)).items


async def test_approved_scheme_alerts_an_eligible_farmer_once_in_their_language(world):
    scheme = await live_scheme(world, SchemeRules(max_land="5", benefit="Rs 6000 a year"))
    await world.container.schemes.approve(world.admin, scheme.id)
    await world.container.matching.match_scheme(scheme.id)
    messages = await inbox(world, world.farmer)
    assert len(messages) == 1
    assert messages[0].type == NotificationType.SCHEME_MATCH
    assert "Rs 6000 a year" in messages[0].body and "पात्र" in messages[0].body
    assert "https://example.org/apply" in messages[0].body


async def test_matching_again_does_not_alert_twice(world):
    scheme = await live_scheme(world, SchemeRules())
    await world.container.schemes.approve(world.admin, scheme.id)
    await world.container.matching.match_scheme(scheme.id)
    await world.container.matching.match_farmer(world.farmer.id)
    assert len(await inbox(world, world.farmer)) == 1


async def test_a_maybe_farmer_creates_a_task_for_the_agent(world):
    scheme = await live_scheme(world, SchemeRules(max_income="100000"))
    await world.container.schemes.approve(world.admin, scheme.id)
    tasks = await inbox(world, world.agent)
    assert [task.type for task in tasks] == [NotificationType.AGENT_TASK]
    assert "annual income" in tasks[0].body
    assert await inbox(world, world.farmer) == []
    matches = await world.container.matching.list_matches(world.agent, scheme.id, PAGE)
    assert matches.items[0].result == MatchResult.MAYBE
    assert matches.items[0].missing_fields == ["annual_income"]


async def test_a_not_eligible_farmer_gets_nothing_but_a_reason(world):
    scheme = await live_scheme(world, SchemeRules(max_land="1"))
    await world.container.schemes.approve(world.admin, scheme.id)
    assert await inbox(world, world.farmer) == []
    match = (await world.container.matching.list_matches(world.admin, scheme.id, PAGE)).items[0]
    assert match.result == MatchResult.NOT_ELIGIBLE and match.reasons


async def test_a_scheme_past_its_deadline_is_not_matched(world):
    scheme = await live_scheme(world, SchemeRules(), deadline=PAST)
    await world.container.schemes.approve(world.admin, scheme.id)
    assert await inbox(world, world.farmer) == []
    assert (await world.container.matching.list_matches(world.admin, scheme.id, PAGE)).total == 0


async def test_a_new_farmer_is_matched_against_live_schemes(world):
    scheme = await live_scheme(world, SchemeRules(states=["Bihar"]))
    await world.container.schemes.approve(world.admin, scheme.id)
    await world.container.matching.refresh_farmer(world.agent, world.farmer.id)
    match = (await world.container.matching.list_matches(world.admin, scheme.id, PAGE)).items[0]
    assert match.result == MatchResult.NOT_ELIGIBLE


async def test_only_an_admin_approves_and_rules_need_saving_first(world):
    scheme = await world.container.schemes.create_scheme(world.agent, scheme_body())
    with pytest.raises(PermissionDeniedError):
        await world.container.schemes.approve(world.agent, scheme.id)
    with pytest.raises(ConflictError):
        await world.container.schemes.approve(world.admin, scheme.id)


async def test_rules_cannot_change_after_approval(world):
    scheme = await live_scheme(world, SchemeRules())
    approved = await world.container.schemes.approve(world.admin, scheme.id)
    assert approved.status == SchemeStatus.APPROVED
    with pytest.raises(ConflictError):
        await world.container.schemes.save_rules(world.agent, scheme.id, SchemeRules())
    with pytest.raises(ConflictError):
        await world.container.schemes.approve(world.admin, scheme.id)


async def test_a_farmer_cannot_add_or_list_schemes(world):
    with pytest.raises(PermissionDeniedError):
        await world.container.schemes.create_scheme(world.farmer, scheme_body())
    with pytest.raises(PermissionDeniedError):
        await world.container.schemes.list_schemes(world.farmer, None, PAGE)


async def test_opening_a_notification_marks_it_read_and_lowers_the_count(world):
    scheme = await live_scheme(world, SchemeRules())
    await world.container.schemes.approve(world.admin, scheme.id)
    notifications = world.container.notifications
    assert (await notifications.unread_count(world.farmer)).count == 1
    message = (await inbox(world, world.farmer))[0]
    opened = await notifications.open_notification(world.farmer, message.id)
    assert opened.status == NotificationStatus.READ and opened.read_at is not None
    assert (await notifications.unread_count(world.farmer)).count == 0


async def test_nobody_can_open_someone_elses_notification(world):
    scheme = await live_scheme(world, SchemeRules())
    await world.container.schemes.approve(world.admin, scheme.id)
    message = (await inbox(world, world.farmer))[0]
    with pytest.raises(NotFoundError):
        await world.container.notifications.open_notification(world.agent, message.id)
    assert await inbox(world, world.other_agent) == []


async def test_an_agent_marks_a_scheme_applied_for_their_own_farmer_only(world):
    scheme = await live_scheme(world, SchemeRules())
    await world.container.schemes.approve(world.admin, scheme.id)
    matching = world.container.matching
    await matching.set_response(world.agent, scheme.id, world.farmer.id, MatchResponse.APPLIED)
    match = (await matching.list_matches(world.agent, scheme.id, PAGE)).items[0]
    assert match.response == MatchResponse.APPLIED
    with pytest.raises(NotFoundError):
        await matching.set_response(
            world.other_agent, scheme.id, world.farmer.id, MatchResponse.NOT_INTERESTED
        )
    assert (await matching.list_matches(world.other_agent, scheme.id, PAGE)).total == 0


async def test_matching_again_keeps_the_response(world):
    scheme = await live_scheme(world, SchemeRules())
    await world.container.schemes.approve(world.admin, scheme.id)
    matching = world.container.matching
    await matching.set_response(world.agent, scheme.id, world.farmer.id, MatchResponse.APPLIED)
    await matching.match_scheme(scheme.id)
    match = (await matching.list_matches(world.admin, scheme.id, PAGE)).items[0]
    assert match.response == MatchResponse.APPLIED


async def test_crops_on_a_cycle_count_for_a_crop_rule(world):
    from tests.farm_world import cycle_body

    field = await world.container.fields.create_field(world.agent, world.farmer.id, field_body())
    await world.container.cycles.create_cycle(world.agent, field.id, cycle_body(world.crop_id))
    scheme = await live_scheme(world, SchemeRules(crops=["wheat"]))
    await world.container.schemes.approve(world.admin, scheme.id)
    assert len(await inbox(world, world.farmer)) == 1


class RecordingChannel:
    def __init__(self):
        self.delivered = []

    async def deliver(self, notification):
        self.delivered.append(notification)


class BrokenChannel:
    async def deliver(self, notification):
        raise RuntimeError("sms is down")


async def test_every_channel_gets_a_new_notification_once_and_a_broken_one_does_not_stop_others(
    world, database
):
    from app.repositories.unit_of_work import DatabaseUnitOfWork

    recorder = RecordingChannel()
    channels: list[NotificationChannel] = [BrokenChannel(), recorder]
    service = NotificationService(lambda: DatabaseUnitOfWork(database), channels, 50)
    notice = PendingNotice(
        world.farmer.id,
        NotificationType.SEASON_REMINDER,
        "EN",
        Text("Sow", "Sow wheat"),
        "key-1",
    )
    assert await service.send(notice) is True
    assert await service.send(notice) is False
    assert len(recorder.delivered) == 1
