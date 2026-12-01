from fastapi import APIRouter, status

from src.depends import GemTypeServiceDep, PaginationDep
from src.schemas.gem_type import GemTypeRequest, GemTypeResponse, GemTypeUpdate

router = APIRouter(prefix="/gem-types", tags=["Gem Types"])


@router.get("/{gem_type_id}", response_model=GemTypeResponse)
async def get_gem_by_id(gem_type_id: int, service: GemTypeServiceDep):
    return await service.get_gem_by_id(gem_type_id=gem_type_id)


@router.get("/", response_model=list[GemTypeResponse])
async def get_gem_types(pagination: PaginationDep, service: GemTypeServiceDep):
    return await service.get_gem_types(limit=pagination.limit, offset=pagination.offset)


# Авторизаци (проверка на админа)
@router.post("/", response_model=GemTypeResponse)
async def create_gem_type(data: GemTypeRequest, service: GemTypeServiceDep):
    return await service.create_gem_type(data=data)


# Авторизаци (проверка на админа)
@router.post(
    "/bulk",
    status_code=status.HTTP_201_CREATED,
)
async def create_many_types(data: list[GemTypeRequest], service: GemTypeServiceDep):
    await service.create_many_types(data=data)


# Авторизаци (проверка на админа)
@router.patch("/{gem_type_id}", response_model=GemTypeResponse)
async def update_gem_type(
    gem_type_id: int, data: GemTypeUpdate, service: GemTypeServiceDep
):
    return await service.update_gem_type(gem_type_id=gem_type_id, data=data)


# Авторизаци (проверка на админа)
@router.delete("/{gem_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_gem_type(gem_type_id: int, service: GemTypeServiceDep):
    await service.delete_gem_type(gem_type_id=gem_type_id)
