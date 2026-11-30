from fastapi import APIRouter, status
from loguru import logger

from src.database import SessionDep
from src.depends import PaginationDep
from src.repositories.gem_type import GemTypeRepository
from src.schemas.gem_type import GemTypeRequest, GemTypeUpdate

router = APIRouter(prefix="/gem-types", tags=["Gem Types"])


@router.get("/{gem_type_id}")
async def get_gem_by_id(gem_type_id: int, session: SessionDep):
    return await GemTypeRepository(session).get_or_raise(id=gem_type_id)


@router.get("/")
async def get_gem_types(session: SessionDep, pagination: PaginationDep):
    all_types = await GemTypeRepository(session).get_all(
        offset=pagination.offset, limit=pagination.limit
    )

    return all_types


# Авторизаци (проверка на админа)
@router.post("/")
async def create_gem_type(data: GemTypeRequest, session: SessionDep):
    new_gem_type = await GemTypeRepository(session).add(data)
    await session.commit()
    logger.info(
        "Gem type created: gem_type={}, name={}", new_gem_type.id, new_gem_type.name
    )
    return new_gem_type


# Авторизаци (проверка на админа)
@router.post(
    "/bulk",
    status_code=status.HTTP_201_CREATED,
)
async def create_many_types(data: list[GemTypeRequest], session: SessionDep):
    await GemTypeRepository(session).add_bulk(data)
    await session.commit()
    logger.info("Gem types created in bulk: count={}", len(data))


# Авторизаци (проверка на админа)
@router.patch("/{gem_type_id}")
async def update_gem_type(gem_type_id: int, data: GemTypeUpdate, session: SessionDep):
    updated_gem_type = await GemTypeRepository(session).update(gem_type_id, data)
    await session.commit()
    logger.info(
        "Gem type updated: gem_type_id={}, name={}",
        updated_gem_type.id,
        updated_gem_type.name,
    )
    return updated_gem_type


# Авторизаци (проверка на админа)
@router.delete("/{gem_type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_gem_type(gem_type_id: int, session: SessionDep):
    await GemTypeRepository(session).delete(gem_type_id)
    await session.commit()
    logger.info("Gem type deleted: gem_type_id={}", gem_type_id)
