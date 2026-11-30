from fastapi import APIRouter, status

from src.database import SessionDep
from src.depends import PaginationDep
from src.schemas.city import CityRequest, CityUpdate
from src.services.city import CityService

router = APIRouter(tags=["Cities"], prefix="/cities")


@router.post("/")
async def create_city(data: CityRequest, session: SessionDep):
    return await CityService.create_city(data=data, session=session)


# Авторизация (только админу)
@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def create_many_cities(data: list[CityRequest], session: SessionDep):
    await CityService.create_many_cities(data=data, session=session)


@router.get("/")
async def get_cities(session: SessionDep, pagination: PaginationDep):
    return await CityService.get_cities(
        session=session, limit=pagination.limit, offset=pagination.offset
    )


@router.get("/{city_id}")
async def get_city_by_id(city_id: int, session: SessionDep):
    return await CityService.get_city_by_id(city_id=city_id, session=session)


# Авторизация (только админу)
@router.patch("/{city_id}")
async def update_city(city_id: int, data: CityUpdate, session: SessionDep):
    return await CityService.update_city(city_id=city_id, data=data, session=session)


# Авторизация (только админу)
@router.delete("/{city_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_city(city_id: int, session: SessionDep):
    return await CityService.delete_city(city_id=city_id, session=session)
