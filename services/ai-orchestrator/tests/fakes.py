from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid4

from app.domain.enums import ThreadStatus
from app.domain.thread import AgentCall
from khetsetu_shared.contracts.chat import ChatMessageRead
from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.contracts.farm import FieldRead
from khetsetu_shared.contracts.master import CropRead
from khetsetu_shared.contracts.people import FarmerRead
from khetsetu_shared.contracts.report import BalanceReport, ReportLine
from khetsetu_shared.contracts.voice import AudioClip
from khetsetu_shared.errors import AssistantUnavailableError
from khetsetu_shared.testing import FARMER_BODY

AGENT = Actor(id=uuid4(), role=Role.AGENT)
ADMIN = Actor(id=uuid4(), role=Role.ADMIN)
FARMER = Actor(id=uuid4(), role=Role.FARMER)
START = datetime(2026, 1, 10, 9, 0, tzinfo=UTC)


class ScriptedLlm:
    def __init__(self, **answers) -> None:
        self.answers = {name: list(items) for name, items in answers.items()}
        self.calls = []

    async def structured(self, schema, system_prompt, user_text):
        self.calls.append((schema.__name__, user_text))
        item = self.answers[schema.__name__].pop(0)
        if isinstance(item, Exception):
            raise item
        return schema.model_validate(item) if isinstance(item, dict) else item

    def count(self, schema_name: str) -> int:
        return sum(1 for name, _ in self.calls if name == schema_name)


def farmer(name: str) -> FarmerRead:
    values = {k: v for k, v in FARMER_BODY.items() if k != "pin"}
    return FarmerRead(
        id=uuid4(),
        agent_id=AGENT.id,
        created_at=START,
        annual_income=None,
        **{**values, "name": name, "phone": f"9{uuid4().int % 10**9:09d}"},
    )


class FakeTools:
    def __init__(self, farmers=(), fields=(), crops=()) -> None:
        self.farmers = list(farmers)
        self.fields = list(fields)
        self.crops = list(crops)
        self.created = []
        self.save_error = None
        self.report = None
        self.report_requests = []
        self.scheme = None
        self.context = None
        self.context_requests = []

    async def list_farmers(self, actor):
        return self.farmers

    async def list_fields(self, actor, farmer_id):
        return self.fields

    async def list_crops(self, actor):
        return self.crops

    async def get_balance_sheet(self, actor, farmer_id, season, year):
        self.report_requests.append((farmer_id, season, year))
        return self.report

    async def get_farm_context(self, actor, farmer_id):
        self.context_requests.append(farmer_id)
        return self.context

    async def get_scheme(self, actor, scheme_id):
        return self.scheme

    async def create_expense(self, actor, farmer_id, data):
        return self._save("expense", actor, farmer_id, data)

    async def create_field(self, actor, farmer_id, data):
        return self._save("field", actor, farmer_id, data)

    async def create_crop_cycle(self, actor, field_id, data):
        return self._save("cycle", actor, field_id, data)

    def _save(self, kind, actor, parent_id, data):
        if self.save_error is not None:
            raise self.save_error
        self.created.append((kind, actor, parent_id, data))


def field(name: str) -> FieldRead:
    return FieldRead(
        id=uuid4(),
        farmer_id=uuid4(),
        name=name,
        area_acres="1.50",
        soil="LOAMY",
        irrigation="CANAL",
        created_at=START,
    )


def crop(name: str) -> CropRead:
    return CropRead(
        id=uuid4(),
        name=name,
        family="Grass",
        suitable_seasons=["RABI"],
        suitable_soils=["LOAMY"],
        water_need="MEDIUM",
        duration_days=120,
    )


class ManualTime:
    def __init__(self) -> None:
        self.now = START

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **delta) -> None:
        self.now += timedelta(**delta)


class MemoryStore:
    def __init__(self, clock: ManualTime) -> None:
        self.clock = clock
        self.threads: dict = {}
        self.logs: list = []
        self.messages: list = []

    def unit_of_work(self):
        return MemoryUnitOfWork(self)


class MemoryUnitOfWork:
    def __init__(self, store: MemoryStore) -> None:
        self.threads = MemoryThreads(store)
        self.logs = MemoryLogs(store)
        self.messages = MemoryMessages(store)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *error):
        return None


class MemoryThreads:
    def __init__(self, store: MemoryStore) -> None:
        self._store = store

    async def find(self, thread_id):
        return self._store.threads.get(thread_id)

    async def save(self, thread):
        stamped = thread.model_copy(update={"updated_at": self._store.clock()})
        self._store.threads[thread.id] = stamped

    async def claim_for_confirmation(self, thread_id, actor_id, not_before):
        thread = self._store.threads.get(thread_id)
        if (
            thread is None
            or thread.actor_id != actor_id
            or thread.status != ThreadStatus.AWAITING_CONFIRMATION
            or thread.updated_at < not_before
        ):
            return None
        claimed = thread.model_copy(update={"status": ThreadStatus.CONFIRMING})
        self._store.threads[thread_id] = claimed
        return claimed


class MemoryLogs:
    def __init__(self, store: MemoryStore) -> None:
        self._store = store

    async def add_calls(self, thread_id, actor, calls: list[AgentCall]):
        self._store.logs.extend((thread_id, actor.id, call) for call in calls)


class MemoryMessages:
    def __init__(self, store: MemoryStore) -> None:
        self._store = store

    async def add_exchange(self, exchange):
        for role, text in (("USER", exchange.question), ("ASSISTANT", exchange.answer)):
            message = ChatMessageRead(role=role, text=text, created_at=self._store.clock())
            self._store.messages.append((exchange.actor_id, message))

    async def recent(self, actor_id, limit):
        mine = [message for owner, message in self._store.messages if owner == actor_id]
        return mine[-limit:]


def report_line(label: str, expense: str, income: str) -> ReportLine:
    profit = Decimal(income) - Decimal(expense)
    result = "PROFIT" if profit > 0 else "LOSS" if profit < 0 else "BREAK_EVEN"
    return ReportLine(
        id=uuid4(),
        label=label,
        expense=expense,
        income=income,
        profit=profit,
        result=result,
    )


def balance_report(*lines: ReportLine, season=None, year=None) -> BalanceReport:
    ordered = sorted(lines, key=lambda line: -line.profit)
    expense = sum((line.expense for line in lines), Decimal("0.00"))
    income = sum((line.income for line in lines), Decimal("0.00"))
    profit = income - expense
    return BalanceReport(
        farmer_id=uuid4(),
        season=season,
        year=year,
        general_cost_mode="GENERAL",
        total_expense=expense,
        total_income=income,
        profit=profit,
        result="PROFIT" if profit > 0 else "LOSS" if profit < 0 else "BREAK_EVEN",
        by_crop=ordered,
        by_field=[],
        by_season=[],
        general_cost=Decimal("0.00"),
        unassigned_income=Decimal("0.00"),
        best_crop=ordered[0] if ordered else None,
        worst_crop=ordered[-1] if ordered else None,
    )


class FakeVoice:
    def __init__(self, heard: str = "", speaking_fails: bool = False) -> None:
        self.heard = heard
        self.speaking_fails = speaking_fails
        self.listened = 0
        self.spoken: list[str] = []

    async def transcribe(self, clip):
        self.listened += 1
        return self.heard

    async def speak(self, text):
        if self.speaking_fails:
            raise AssistantUnavailableError("no voice")
        self.spoken.append(text)
        return AudioClip.from_bytes(b"RIFFspeech", "audio/wav")
