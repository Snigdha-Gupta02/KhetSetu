from dataclasses import dataclass
from datetime import date

from app.container import ServiceContainer, build_container
from app.repositories.unit_of_work import DatabaseUnitOfWork
from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.contracts.farm import CycleCreate, ExpenseCreate, FieldCreate
from khetsetu_shared.contracts.income import IncomeCreate
from khetsetu_shared.contracts.master import CropCreate

from tests.conftest import build_settings
from tests.farmer_data import PROFILE


@dataclass
class World:
    container: ServiceContainer
    admin: Actor
    agent: Actor
    other_agent: Actor
    farmer: Actor
    crop_id: object


def field_body(**changes) -> FieldCreate:
    values = {"name": "North Field", "area_acres": "1.50", "soil": "LOAMY", "irrigation": "CANAL"}
    return FieldCreate(**{**values, **changes})


def expense_body(**changes) -> ExpenseCreate:
    values = {
        "category": "FERTILISER",
        "item": "Urea",
        "quantity": "50",
        "unit": "kg",
        "amount": "1350.00",
        "date": date.today(),
    }
    return ExpenseCreate(**{**values, **changes})


def cycle_body(crop_id, **changes) -> CycleCreate:
    values = {
        "crop_id": crop_id,
        "season": "RABI",
        "year": 2026,
        "sowing_date": date(2026, 11, 10),
        "area_acres": "1.00",
    }
    return CycleCreate(**{**values, **changes})


async def create_world(database, migrated_database: str) -> World:
    def factory() -> DatabaseUnitOfWork:
        return DatabaseUnitOfWork(database)

    async with factory() as uow:
        admin = await uow.users.add_user("boss", "h", Role.ADMIN, None)
        agent = await uow.users.add_user("agent1", "h", Role.AGENT, admin.id)
        other = await uow.users.add_user("agent2", "h", Role.AGENT, admin.id)
        farmer = await uow.farmers.add_farmer(PROFILE, "h", agent.id, agent.id)
        crop = await uow.crops.add_crop(
            CropCreate(
                name="Wheat",
                family="Cereal",
                suitable_seasons=["RABI"],
                suitable_soils=["LOAMY", "CLAY"],
                water_need="MEDIUM",
                duration_days=120,
            ),
            admin.id,
        )
    container = build_container(build_settings(migrated_database), database)
    return World(
        container=container,
        admin=Actor(id=admin.id, role=Role.ADMIN),
        agent=Actor(id=agent.id, role=Role.AGENT),
        other_agent=Actor(id=other.id, role=Role.AGENT),
        farmer=Actor(id=farmer.id, role=Role.FARMER),
        crop_id=crop.id,
    )


def income_body(**changes) -> IncomeCreate:
    values = {
        "type": "SUBSIDY",
        "amount": "2000.00",
        "date": date(2026, 4, 1),
    }
    return IncomeCreate(**{**values, **changes})
