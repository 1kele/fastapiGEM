from fastapi import APIRouter, status

from src.depends import CityServiceDep, PaginationDep
from src.schemas.city import CityRequest, CityResponse, CityUpdate

router = APIRouter(tags=["Cities"], prefix="/cities")


@router.post("/", response_model=CityResponse)
async def create_city(data: CityRequest, service: CityServiceDep):
    return await service.create_city(data=data)


# Авторизация (только админу)
@router.post("/bulk", status_code=status.HTTP_201_CREATED)
async def create_many_cities(data: list[CityRequest], service: CityServiceDep):
    await service.create_many_cities(data=data)


@router.get("/", response_model=list[CityResponse])
async def get_cities(service: CityServiceDep, pagination: PaginationDep):
    return await service.get_cities(limit=pagination.limit, offset=pagination.offset)


@router.get("/{city_id}", response_model=CityResponse)
async def get_city_by_id(city_id: int, service: CityServiceDep):
    return await service.get_city_by_id(city_id=city_id)


# Авторизация (только админу)
@router.patch("/{city_id}", response_model=CityResponse)
async def update_city(city_id: int, data: CityUpdate, service: CityServiceDep):
    return await service.update_city(city_id=city_id, data=data)


# Авторизация (только админу)
@router.delete("/{city_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_city(city_id: int, service: CityServiceDep):
    await service.delete_city(city_id=city_id)
