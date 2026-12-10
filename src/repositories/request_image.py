from sqlalchemy import func, select

from src.models import RequestImageORM
from src.repositories.base import BaseRepository


class RequestImageRepository(BaseRepository[RequestImageORM]):
    model = RequestImageORM

    async def get_request_images_stats(self, request_id: int) -> tuple[int, int]:
        stmt = (
            select(func.count(), func.coalesce(func.max(self.model.position), 0))
            .select_from(self.model)
            .where(self.model.request_id == request_id)
        )
        instance = await self.session.execute(stmt)
        count, max_position = instance.one()
        return count, max_position
