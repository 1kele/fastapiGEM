import asyncio

from loguru import logger
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import setting
from src.services.request import RequestServices
from src.workers.celery_app import celery_app


async def _expire_request():
    engine = create_async_engine(setting.get_db_url())
    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_maker() as session:
            logger.debug("Database session opened")
            updated_count = await RequestServices.set_request_expired(session=session)

            if updated_count > 0:
                logger.info("Expired request updated: count={}", updated_count)
            else:
                logger.debug("No expire request found")
    except Exception:
        logger.exception("Failed to expire request")
        raise
    finally:
        await engine.dispose()
        logger.debug("Database engine disposed")


@celery_app.task(name="expire_request", ignore_result=True)
def expire_request():
    asyncio.run(_expire_request())
