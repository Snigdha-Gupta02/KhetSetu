from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

from app.domain.login import LoginRecord, LoginState
from khetsetu_shared.contracts.common import Role


class FakeUserRepository:
    def __init__(self, users: dict) -> None:
        self._users = users

    async def add_user(self, username, password_hash, role, created_by):
        user = SimpleNamespace(
            id=uuid4(),
            username=username,
            password_hash=password_hash,
            role=role,
            created_by=created_by,
            created_at=datetime.now(UTC),
            failed_login_count=0,
            locked_until=None,
        )
        self._users[user.id] = user
        return user

    async def find_by_username(self, username):
        return next((u for u in self._users.values() if u.username == username), None)

    async def find_by_id(self, user_id):
        return self._users.get(user_id)

    async def list_agents(self, page):
        agents = [u for u in self._users.values() if u.role == Role.AGENT]
        return agents[page.offset : page.offset + page.limit], len(agents)

    async def find_login_record(self, username):
        user = await self.find_by_username(username)
        if user is None:
            return None
        state = LoginState(user.failed_login_count, user.locked_until)
        return LoginRecord(user.id, user.role, user.password_hash, state)

    async def lock_login_state(self, user_id):
        user = self._users[user_id]
        return LoginState(user.failed_login_count, user.locked_until)

    async def update_login_state(self, user_id, state):
        user = self._users[user_id]
        user.failed_login_count = state.failed_login_count
        user.locked_until = state.locked_until


class FakeFarmerRepository:
    def __init__(self, farmers: dict) -> None:
        self._farmers = farmers

    async def add_farmer(self, profile, pin_hash, agent_id, created_by):
        farmer = SimpleNamespace(
            id=uuid4(),
            **profile.model_dump(exclude={"pin"}),
            pin_hash=pin_hash,
            agent_id=agent_id,
            created_by=created_by,
            created_at=datetime.now(UTC),
            failed_login_count=0,
            locked_until=None,
        )
        self._farmers[farmer.id] = farmer
        return farmer

    async def find_by_id(self, farmer_id):
        return self._farmers.get(farmer_id)

    async def find_by_phone(self, phone):
        return next((f for f in self._farmers.values() if f.phone == phone), None)

    async def list_farmers(self, agent_id, page):
        farmers = [f for f in self._farmers.values() if agent_id in (None, f.agent_id)]
        return farmers[page.offset : page.offset + page.limit], len(farmers)

    async def update_agent(self, farmer_id, agent_id):
        self._farmers[farmer_id].agent_id = agent_id

    async def find_login_record(self, phone):
        farmer = await self.find_by_phone(phone)
        if farmer is None:
            return None
        state = LoginState(farmer.failed_login_count, farmer.locked_until)
        return LoginRecord(farmer.id, Role.FARMER, farmer.pin_hash, state)

    async def lock_login_state(self, farmer_id):
        farmer = self._farmers[farmer_id]
        return LoginState(farmer.failed_login_count, farmer.locked_until)

    async def update_login_state(self, farmer_id, state):
        farmer = self._farmers[farmer_id]
        farmer.failed_login_count = state.failed_login_count
        farmer.locked_until = state.locked_until


@dataclass
class FakeStore:
    users: dict = field(default_factory=dict)
    farmers: dict = field(default_factory=dict)

    def unit_of_work(self) -> "FakeUnitOfWork":
        return FakeUnitOfWork(self)


class FakeUnitOfWork:
    def __init__(self, store: FakeStore) -> None:
        self.users = FakeUserRepository(store.users)
        self.farmers = FakeFarmerRepository(store.farmers)

    async def __aenter__(self):
        return self

    async def __aexit__(self, error_type, error, traceback):
        return None


class FakeClock:
    def __init__(self) -> None:
        self.now = datetime(2030, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now
