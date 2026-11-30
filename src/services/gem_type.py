from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import GemTypeORM
from src.repositories.gem_type import GemTypeRepository
from src.schemas.gem_type import GemTypeRequest, GemTypeUpdate


class GemTypeService:
    @staticmethod
    async def create_gem_type(
        data: GemTypeRequest, session: AsyncSession
    ) -> GemTypeORM:
        new_gem_type = await GemTypeRepository(session).add(data)
        await session.commit()
        logger.info(
            "Gem type created: gem_type_id={}, name={}",
            new_gem_type.id,
            new_gem_type.name,
        )
        return new_gem_type

    @staticmethod
    async def get_gem_by_id(gem_type_id: int, session: AsyncSession):
        return await GemTypeRepository(session).get_or_raise(id=gem_type_id)

    @staticmethod
    async def get_gem_types(limit: int, offset: int, session: AsyncSession):
        all_types = await GemTypeRepository(session).get_all(limit=limit, offset=offset)

        return all_types

    @staticmethod
    async def create_many_types(
        data: list[GemTypeRequest], session: AsyncSession
    ) -> None:
        await GemTypeRepository(session).add_bulk(data)
        await session.commit()
        logger.info("Gem types created in bulk: count={}", len(data))

    @staticmethod
    async def update_gem_type(
        gem_type_id: int, data: GemTypeUpdate, session: AsyncSession
    ) -> GemTypeORM:
        updated_gem_type = await GemTypeRepository(session).update(gem_type_id, data)
        await session.commit()
        logger.info(
            "Gem type updated: gem_type_id={}, name={}",
            updated_gem_type.id,
            updated_gem_type.name,
        )
        return updated_gem_type

    @staticmethod
    async def delete_gem_type(gem_type_id: int, session: AsyncSession) -> None:
        await GemTypeRepository(session).delete(gem_type_id)
        await session.commit()
        logger.info("Gem type deleted: gem_type_id={}", gem_type_id)
