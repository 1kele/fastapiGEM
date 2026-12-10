from contextvars import ContextVar
from typing import Annotated

from fastapi import Depends
from loguru import logger
from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from src.config import setting

engine = create_async_engine(setting.get_db_url())
async_session_maker = async_sessionmaker(engine, expire_on_commit=False)
db_query_count: ContextVar[dict[str, int] | None] = ContextVar(
    "db_query_count", default=None
)


async def get_session():
    async with async_session_maker() as session:
        yield session


@event.listens_for(engine.sync_engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    counter = db_query_count.get()
    if counter is not None:
        counter["count"] += 1
        logger.debug("SQL #{}: {}", counter["count"], statement)


SessionDep = Annotated[AsyncSession, Depends(get_session)]


class Base(DeclarativeBase):
    id: Mapped[int] = mapped_column(primary_key=True)
