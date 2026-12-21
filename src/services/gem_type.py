from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import GemTypeORM
from src.repositories.gem_type import GemTypeRepository
from src.schemas.gem_type import GemTypeRequest, GemTypeUpdate


class GemTypeService:
    def __init__(self, repository: GemTypeRepository, session: AsyncSession):
        self.repository = repository
        self.session = session

    async def create_gem_type(self, data: GemTypeRequest) -> GemTypeORM:
        new_gem_type = await self.repository.add(data)
        await self.session.commit()
        logger.info(
            "Gem type created: gem_type_id={}, name={}",
            new_gem_type.id,
            new_gem_type.name,
        )
        return new_gem_type

    async def get_gem_by_id(self, gem_type_id: int):
        return await self.repository.get_or_raise(id=gem_type_id)

    async def get_gem_types(self, limit: int, offset: int):
        all_types = await self.repository.get_all(limit=limit, offset=offset)

        return all_types

    async def create_many_types(self, data: list[GemTypeRequest]) -> None:
        await self.repository.add_bulk(data)
        await self.session.commit()
        logger.info("Gem types created in bulk: count={}", len(data))

    async def update_gem_type(
        self, gem_type_id: int, data: GemTypeUpdate
    ) -> GemTypeORM:
        updated_gem_type = await self.repository.update(gem_type_id, data)
        await self.session.commit()
        logger.info(
            "Gem type updated: gem_type_id={}, name={}",
            updated_gem_type.id,
            updated_gem_type.name,
        )
        return updated_gem_type

    async def delete_gem_type(self, gem_type_id: int) -> None:
        await self.repository.delete(gem_type_id)
        await self.session.commit()
        logger.info("Gem type deleted: gem_type_id={}", gem_type_id)
