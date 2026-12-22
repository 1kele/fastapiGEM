from collections.abc import Sequence

from sqlalchemy import select

from src.models import OutBoxEventORM
from src.repositories.base import BaseRepository


class OutBoxEventRepository(BaseRepository[OutBoxEventORM]):
    model = OutBoxEventORM

    async def get_events(self, limit: int | None = 20) -> Sequence[OutBoxEventORM]:
        stmt = (
            select(self.model)
            .where(self.model.published_at.is_(None))
            .order_by(self.model.created_at.asc(), self.model.id.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()
