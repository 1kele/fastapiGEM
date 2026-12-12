from collections.abc import Sequence

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import CityORM
from src.repositories.city import CityRepository
from src.schemas.city import CityRequest, CityUpdate


class CityService:
    def __init__(self, repository: CityRepository, session: AsyncSession):
        self.repository = repository
        self.session = session

    async def create_city(self, data: CityRequest) -> CityORM:
        new_city = await self.repository.add(data)
        await self.session.commit()
        logger.info("City created: city_id={}, name={}", new_city.id, new_city.name)
        return new_city

    async def create_many_cities(self, data: list[CityRequest]) -> None:
        await self.repository.add_bulk(data)
        await self.session.commit()
        logger.info("Cities created in bulk: count={}", len(data))

    async def get_cities(self, limit: int, offset: int) -> Sequence[CityORM]:
        return await self.repository.get_all(limit=limit, offset=offset)

    async def get_city_by_id(self, city_id: int) -> CityORM:
        return await self.repository.get_or_raise(id=city_id)

    async def update_city(self, city_id: int, data: CityUpdate) -> CityORM:
        updated_city = await self.repository.update(id=city_id, data=data)
        await self.session.commit()
        logger.info(
            "City updated: city_id={}, name={}", updated_city.id, updated_city.name
        )
        return updated_city

    async def delete_city(self, city_id: int) -> None:
        await self.repository.delete(id=city_id)
        await self.session.commit()
        logger.info("City deleted: city_id={}", city_id)
