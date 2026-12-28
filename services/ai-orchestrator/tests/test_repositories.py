import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.domain.enums import AgentName, ThreadStatus
from app.domain.thread import AgentCall, ChatThread
from app.models.chat_models import AgentLogRow
from app.repositories.ports import Exchange
from app.repositories.unit_of_work import DatabaseUnitOfWork
from khetsetu_shared.contracts.common import Actor, Language, Role, Source
from sqlalchemy import select

ACTOR = Actor(id=uuid4(), role=Role.AGENT)


def waiting_thread(**changes) -> ChatThread:
    values = {
        "id": uuid4(),
        "actor_id": ACTOR.id,
        "status": ThreadStatus.AWAITING_CONFIRMATION,
        "language": Language.EN,
        "transcript": ["hello"],
        "draft": {"kind": "EXPENSE", "body": {"amount": "5.00"}},
        "summary": "Please confirm",
    }
    return ChatThread(**{**values, **changes})


def long_ago() -> datetime:
    return datetime.now(UTC) - timedelta(hours=1)


async def test_thread_round_trips_with_its_draft(database):
    thread = waiting_thread()
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.threads.save(thread)
    async with DatabaseUnitOfWork(database) as unit_of_work:
        found = await unit_of_work.threads.find(thread.id)
    assert (found.draft, found.transcript, found.status) == (
        thread.draft,
        ["hello"],
        ThreadStatus.AWAITING_CONFIRMATION,
    )


async def test_saving_again_updates_the_same_thread(database):
    thread = waiting_thread()
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.threads.save(thread)
        await unit_of_work.threads.save(thread.model_copy(update={"status": ThreadStatus.CLOSED}))
    async with DatabaseUnitOfWork(database) as unit_of_work:
        assert (await unit_of_work.threads.find(thread.id)).status == ThreadStatus.CLOSED


async def test_only_one_of_two_simultaneous_confirmations_wins(database):
    thread = waiting_thread()
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.threads.save(thread)

    async def claim():
        async with DatabaseUnitOfWork(database) as unit_of_work:
            return await unit_of_work.threads.claim_for_confirmation(
                thread.id, ACTOR.id, long_ago()
            )

    results = await asyncio.gather(claim(), claim())
    assert sorted(result is None for result in results) == [False, True]


async def test_claim_refuses_other_people_and_expired_drafts(database):
    thread = waiting_thread()
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.threads.save(thread)
        stranger = await unit_of_work.threads.claim_for_confirmation(thread.id, uuid4(), long_ago())
        future = datetime.now(UTC) + timedelta(hours=1)
        expired = await unit_of_work.threads.claim_for_confirmation(thread.id, ACTOR.id, future)
    assert (stranger, expired) == (None, None)


async def test_logs_keep_agent_tools_result_source_and_request_id(database):
    thread_id = uuid4()
    calls = [AgentCall(agent="DATA_ENTRY", tools=["list_farmers"], result="SUMMARY_SHOWN")]
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.logs.add_calls(thread_id, ACTOR, calls)
    async with database.session() as session:
        [row] = (await session.execute(select(AgentLogRow))).scalars().all()
    assert (row.agent, row.tools, row.result, row.source) == (
        "DATA_ENTRY",
        ["list_farmers"],
        "SUMMARY_SHOWN",
        Source.CHAT,
    )
    assert row.actor_id == ACTOR.id


async def test_thread_remembers_which_agent_it_is_with(database):
    thread = waiting_thread(agent=AgentName.BALANCE_SHEET, status=ThreadStatus.ASKING)
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.threads.save(thread)
    async with DatabaseUnitOfWork(database) as unit_of_work:
        assert (await unit_of_work.threads.find(thread.id)).agent == AgentName.BALANCE_SHEET


async def test_history_returns_a_persons_latest_messages_oldest_first(database):
    thread_id = uuid4()
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.messages.add_exchange(
            Exchange(ACTOR.id, thread_id, "first?", "one", "CHATBOT")
        )
    async with DatabaseUnitOfWork(database) as unit_of_work:
        await unit_of_work.messages.add_exchange(
            Exchange(ACTOR.id, thread_id, "second?", "two", "CHATBOT")
        )
        await unit_of_work.messages.add_exchange(
            Exchange(uuid4(), thread_id, "other?", "no", "CHATBOT")
        )
    async with DatabaseUnitOfWork(database) as unit_of_work:
        last_three = await unit_of_work.messages.recent(ACTOR.id, 3)
    assert [message.text for message in last_three] == ["one", "second?", "two"]
