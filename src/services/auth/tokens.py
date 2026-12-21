from datetime import UTC, datetime

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions.auth import (
    InvalidRefreshTokenError,
)
from src.models import UserORM
from src.repositories.refresh_token import RefreshTokenRepository
from src.repositories.user import UserRepository
from src.schemas.refresh_token import RefreshTokenRequest, TokenResponse
from src.utils.tokens import (
    create_access_token,
    create_refresh_token,
    create_token_hash,
)


class TokenService:
    def __init__(
        self,
        user_repository: UserRepository,
        refresh_token_repository: RefreshTokenRepository,
        session: AsyncSession,
    ):
        self.repository = user_repository
        self.refresh_token_repository = refresh_token_repository
        self.session = session

    async def issue_tokens(self, user: UserORM) -> TokenResponse:
        access_token = create_access_token(user)
        refresh_token = create_refresh_token()
        hash_refresh_token = create_token_hash(refresh_token)

        await self.refresh_token_repository.add(
            RefreshTokenRequest(user_id=user.id, token_hash=hash_refresh_token)
        )

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def refresh(self, refresh_token: str | None) -> TokenResponse:
        if not refresh_token:
            raise InvalidRefreshTokenError("Refresh token is missing")

        hash_refresh_token = create_token_hash(refresh_token)
        token_info = await self.refresh_token_repository.get_token(
            token_hash=hash_refresh_token
        )

        if not token_info:
            raise InvalidRefreshTokenError("Invalid refresh token")

        if datetime.now(UTC) >= token_info.expires_at:
            raise InvalidRefreshTokenError("Refresh token expired")

        if token_info.revoked_at is not None:
            raise InvalidRefreshTokenError("Refresh token has been revoked")

        user = await self.repository.get_or_raise(id=token_info.user_id)

        tokens = await self.issue_tokens(user)

        token_info.revoked_at = datetime.now(UTC)

        await self.session.commit()

        logger.info("Updated refresh token: user_id={}", user.id)

        return tokens

    async def logout(self, refresh_token: str):
        hash_refresh_token = create_token_hash(refresh_token)
        token_info = await self.refresh_token_repository.get_token(
            token_hash=hash_refresh_token
        )
        if token_info is None:
            return

        token_info.revoked_at = datetime.now(UTC)
        await self.session.commit()
        logger.info(
            "Successfully revoked refresh token: token_id={}, user_id={}",
            token_info.id,
            token_info.user_id,
        )
