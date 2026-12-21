from sqlalchemy import select

from src.models import RefreshTokenORM
from src.repositories.base import BaseRepository


class RefreshTokenRepository(BaseRepository[RefreshTokenORM]):
    model = RefreshTokenORM

    async def get_token(self, token_hash: str) -> RefreshTokenORM | None:
        stmt = (
            select(RefreshTokenORM)
            .where(RefreshTokenORM.token_hash == token_hash)
            .with_for_update()
        )
        instance = await self.session.execute(stmt)

        return instance.scalar_one_or_none()
