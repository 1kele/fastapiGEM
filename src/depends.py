from datetime import datetime
from typing import Annotated

from fastapi.params import Depends, Query

from src.database import SessionDep
from src.enums.user_role import UserRole
from src.repositories.city import CityRepository
from src.repositories.gem_type import GemTypeRepository
from src.repositories.offer import OfferRepository
from src.repositories.request import RequestRepository
from src.schemas.pagination import PaginationParams
from src.schemas.request import RequestFilter
from src.schemas.user import UserResponse
from src.services.city import CityService
from src.services.gem_type import GemTypeService
from src.services.offer import OfferService
from src.services.request import RequestServices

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


async def get_gem_type_service(session: SessionDep):
    repository = GemTypeRepository(session)
    service = GemTypeService(repository=repository, session=session)
    return service


async def get_request_service(session: SessionDep):
    repository = RequestRepository(session)
    service = RequestServices(repository=repository, session=session)
    return service


async def get_offer_service(session: SessionDep):
    repository = OfferRepository(session)
    service = OfferService(repository=repository, session=session)
    return service


CurrentUserDep = Annotated[UserResponse, Depends(get_current_user)]
RequestFilterDep = Annotated[RequestFilter, Query()]
CityServiceDep = Annotated[CityService, Depends(get_city_service)]
GemTypeServiceDep = Annotated[GemTypeService, Depends(get_gem_type_service)]
RequestServiceDep = Annotated[RequestServices, Depends(get_request_service)]
OfferServiceDep = Annotated[OfferService, Depends(get_offer_service)]
