from sqlalchemy import select

from src.exceptions.auth import InvalidMagicLinkTokenError
from src.models import MagicLinkORM
from src.repositories.base import BaseRepository


class MagicLinkRepository(BaseRepository[MagicLinkORM]):
    model = MagicLinkORM

    async def get_by_token_hash_for_update(self, token_hash: str):
        stmt = (
            select(self.model)
            .where(self.model.token_hash == token_hash)
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        instance = result.scalar_one_or_none()
        if not instance:
            raise InvalidMagicLinkTokenError("Invalid or expired magic link")

        return instance
