from sqlalchemy import select

from src.exceptions.base import NotFoundError
from src.models import UserORM
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[UserORM]):
    model = UserORM

    async def get_user_for_update(self, user_id: int) -> UserORM:
        stmt = select(self.model).where(self.model.id == user_id).with_for_update()
        inspect = await self.session.execute(stmt)
        if not inspect:
            raise NotFoundError("User not found")
        return inspect.scalar_one()
