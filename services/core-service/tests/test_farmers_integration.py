from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import DatabaseUnitOfWork
from app.services.farmer_access import FarmerAccessPolicy
from app.services.farmer_service import FarmerService
from khetsetu_shared.contracts.common import Actor, PageRequest, Role

from tests.farmer_data import PROFILE


async def test_create_list_and_reassign_against_database(database):
    async with DatabaseUnitOfWork(database) as uow:
        first = await uow.users.add_user("a1", "h", Role.AGENT, None)
        second = await uow.users.add_user("a2", "h", Role.AGENT, None)
    service = FarmerService(
        lambda: DatabaseUnitOfWork(database), PasswordHasher(), FarmerAccessPolicy(), 50
    )
    agent = Actor(id=first.id, role=Role.AGENT)
    admin = Actor(id=first.id, role=Role.ADMIN)
    farmer = await service.create_farmer(agent, PROFILE)
    assert (await service.list_farmers(agent, PageRequest())).total == 1
    await service.assign_agent(admin, farmer.id, second.id)
    assert (await service.list_farmers(agent, PageRequest())).total == 0
    assert (await service.get_farmer(admin, farmer.id)).agent_id == second.id
