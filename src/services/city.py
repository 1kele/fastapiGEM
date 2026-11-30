from collections.abc import Sequence

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.models import CityORM
from src.repositories.city import CityRepository
from src.schemas.city import CityRequest, CityUpdate


class CityService:
    @staticmethod
    async def create_city(data: CityRequest, session: AsyncSession) -> CityORM:
        new_city = await CityRepository(session).add(data)
        await session.commit()
        logger.info("City created: city_id={}, name={}", new_city.id, new_city.name)
        return new_city

    @staticmethod
    async def create_many_cities(
        data: list[CityRequest], session: AsyncSession
    ) -> None:
        await CityRepository(session).add_bulk(data)
        await session.commit()
        logger.info("Cities created in bulk: count={}", len(data))

    @staticmethod
    async def get_cities(
        limit: int, offset: int, session: AsyncSession
    ) -> Sequence[CityORM]:
        return await CityRepository(session).get_all(limit=limit, offset=offset)

    @staticmethod
    async def get_city_by_id(city_id: int, session: AsyncSession) -> CityORM:
        return await CityRepository(session).get_or_raise(id=city_id)

    @staticmethod
    async def update_city(
        city_id: int, data: CityUpdate, session: AsyncSession
    ) -> CityORM:
        updated_city = await CityRepository(session).update(id=city_id, data=data)
        await session.commit()
        logger.info(
            "City updated: city_id={}, name={}", updated_city.id, updated_city.name
        )
        return updated_city

    @staticmethod
    async def delete_city(city_id: int, session: AsyncSession) -> None:
        await CityRepository(session).delete(id=city_id)
        await session.commit()
        logger.info("City deleted: city_id={}", city_id)
