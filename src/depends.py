from datetime import datetime
from typing import Annotated

from fastapi.params import Depends, Query

from src.database import SessionDep
from src.enums.user_role import UserRole
from src.repositories.city import CityRepository
from src.schemas.pagination import PaginationParams
from src.schemas.request import RequestFilter
from src.schemas.user import UserResponse
from src.services.city import CityService

PaginationDep = Annotated[PaginationParams, Query()]


async def get_current_user():
    return UserResponse(
        id=1,
        city_id=1,
        first_name="Тестовый",
        last_name="Пользователь",
        email="test@example.com",
        phone="89618239112",
        date_of_birth=datetime(2000, 12, 12),
        organization="GemScout",
        experience=2,
        address="Тестовый адрес",
        role=UserRole.USER,
    )


async def get_city_service(session: SessionDep):
    repository = CityRepository(session)
    service = CityService(repository=repository, session=session)
    return service


CurrentUserDep = Annotated[UserResponse, Depends(get_current_user)]
RequestFilterDep = Annotated[RequestFilter, Query()]
CityServiceDep = Annotated[CityService, Depends(get_city_service)]
