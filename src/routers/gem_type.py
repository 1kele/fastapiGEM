from fastapi import APIRouter, status

from src.database import SessionDep
from src.depends import PaginationDep
from src.schemas.gem_type import GemTypeRequest, GemTypeUpdate
from src.services.gem_type import GemTypeService

router = APIRouter(prefix="/gem-types", tags=["Gem Types"])


@router.get("/{gem_type_id}")
async def get_gem_by_id(gem_type_id: int, session: SessionDep):
    return await GemTypeService.get_gem_by_id(gem_type_id=gem_type_id, session=session)


@router.get("/")
async def get_gem_types(pagination: PaginationDep, session: SessionDep):
    return await GemTypeService.get_gem_types(
        limit=pagination.limit, offset=pagination.offset, session=session
    )


# Авторизаци (проверка на админа)
@router.post("/")
async def create_gem_type(data: GemTypeRequest, session: SessionDep):
    return await GemTypeService.create_gem_type(data=data, session=session)


# Авторизаци (проверка на админа)
@router.post(
    "/bulk",
    status_code=status.HTTP_201_CREATED,
)
async def create_many_types(data: list[GemTypeRequest], session: SessionDep):
    await GemTypeService.create_many_types(data=data, session=session)


# Авторизаци (проверка на админа)
@router.patch("/{gem_type_id}")
async def update_gem_type(gem_type_id: int, data: GemTypeUpdate, session: SessionDep):
    return await GemTypeService.update_gem_type(
        gem_type_id=gem_type_id, data=data, session=session
    )


# Авторизаци (проверка на админа)
@router.delete("/{gem_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_gem_type(gem_type_id: int, session: SessionDep):
    await GemTypeService.delete_gem_type(gem_type_id=gem_type_id, session=session)
