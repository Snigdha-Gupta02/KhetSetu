import time
from datetime import date
from decimal import Decimal

import pytest
from khetsetu_shared.contracts.advice import AskAgentRequest
from khetsetu_shared.contracts.common import NotificationType, PageRequest
from khetsetu_shared.errors import NotFoundError, PermissionDeniedError

from tests.farm_world import cycle_body, expense_body, field_body, income_body

PAGE = PageRequest(limit=50)
QUESTION = AskAgentRequest(question="Which fertiliser should I use for wheat?")


async def agent_tasks(world):
    page = await world.container.notifications.list_notifications(world.agent, PAGE)
    return [n for n in page.items if n.type == NotificationType.AGENT_TASK]


async def test_a_farmer_sees_their_own_fields_soil_and_crops(world):
    field = await world.container.fields.create_field(world.agent, world.farmer.id, field_body())
    await world.container.cycles.create_cycle(world.agent, field.id, cycle_body(world.crop_id))
    context = await world.container.farm_context.get_context(world.farmer, world.farmer.id)
    assert context.farmer_name == "Ramesh"
    assert context.fields[0].soil == "LOAMY"
    assert context.fields[0].cycles[0].crop == "Wheat"


async def test_nobody_else_can_read_a_farmers_context(world):
    with pytest.raises(NotFoundError):
        await world.container.farm_context.get_context(world.other_agent, world.farmer.id)


async def test_ask_my_field_agent_creates_a_task_with_the_question(world):
    await world.container.questions.ask_agent(world.farmer, QUESTION)
    tasks = await agent_tasks(world)
    assert len(tasks) == 1 and QUESTION.question in tasks[0].body and "Ramesh" in tasks[0].title


async def test_asking_the_same_question_twice_makes_one_task(world):
    await world.container.questions.ask_agent(world.farmer, QUESTION)
    await world.container.questions.ask_agent(world.farmer, QUESTION)
    assert len(await agent_tasks(world)) == 1


async def test_only_farmers_can_ask(world):
    with pytest.raises(PermissionDeniedError):
        await world.container.questions.ask_agent(world.agent, QUESTION)


async def test_a_balance_sheet_with_many_records_is_ready_in_under_3_seconds(world):
    field = await world.container.fields.create_field(world.agent, world.farmer.id, field_body())
    cycle = await world.container.cycles.create_cycle(
        world.agent, field.id, cycle_body(world.crop_id)
    )
    for day in range(1, 61):
        await world.container.expenses.create_expense(
            world.agent,
            world.farmer.id,
            expense_body(item=f"Item {day}", amount=str(10 + day), date=date(2026, 1, 1)),
        )
    await world.container.incomes.create_income(
        world.agent, world.farmer.id, income_body(cycle_id=cycle.id)
    )
    start = time.perf_counter()
    report = await world.container.reports.balance_sheet(world.agent, world.farmer.id, None, None)
    assert time.perf_counter() - start < 3
    assert report.total_income == Decimal("2000.00")
