import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.config import setting
from src.services.request import RequestServices
from workers.celery_app import celery_app


async def _expire_request():
    engine = create_async_engine(setting.get_db_url())
    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_maker() as session:
            await RequestServices.set_request_expired(session=session)
            await session.commit()
    finally:
        await engine.dispose()


@celery_app.task(name="expire_request", ignore_result=True)
def expire_request():
    asyncio.run(_expire_request())
