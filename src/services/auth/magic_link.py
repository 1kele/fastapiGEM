import secrets
from datetime import UTC, datetime

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import setting
from src.exceptions.auth import (
    InvalidMagicLinkTokenError,
    MagicLinkTokenAlreadyUsedError,
)
from src.messaging.schemas import MagicLinkRequestedEvent
from src.messaging.topics import KafkaTopic
from src.repositories.magic_link import MagicLinkRepository
from src.repositories.outbox_event import OutBoxEventRepository
from src.repositories.user import UserRepository
from src.schemas.auth import UserMagicLinkRegister
from src.schemas.magic_link import MagicTokenRequest
from src.schemas.outbox import OutBoxEventCreate
from src.schemas.refresh_token import TokenResponse
from src.services.auth.tokens import TokenService
from src.utils.tokens import create_token_hash


class MagicLinkService:
    def __init__(
        self,
        user_repository: UserRepository,
        magic_link: MagicLinkRepository,
        outbox: OutBoxEventRepository,
        session: AsyncSession,
    ):
        self.repository = user_repository
        self.magic_link = magic_link
        self.outbox = outbox
        self.session = session

    async def send_magic_link(self, email: str) -> None:
        token = secrets.token_urlsafe(32)
        magic_link = f"{setting.FRONTEND_URL}/auth/verify?token={token}"
        try:
            await self.magic_link.add(
                MagicTokenRequest(email=email, token_hash=create_token_hash(token))
            )
            event = MagicLinkRequestedEvent(email=email, link=magic_link)
            await self.outbox.add(
                OutBoxEventCreate(
                    topic=KafkaTopic.MAGIC_LINK_SEND.value,
                    payload=event.model_dump(mode="json"),
                )
            )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            logger.exception("Cannot add magic link")
            raise

    async def verify_token(self, token: str, service: TokenService) -> TokenResponse:
        token_hash = create_token_hash(token)
        try:
            magic_link = await self.magic_link.get_by_token_hash_for_update(
                token_hash=token_hash
            )
            if magic_link.expires_at <= datetime.now(UTC):
                raise InvalidMagicLinkTokenError("This link is not active")
            if magic_link.used_at is not None:
                raise MagicLinkTokenAlreadyUsedError("This link has already been used")
            user = await self.repository.get(email=magic_link.email)
            magic_link.used_at = datetime.now(UTC)
            if user is None:
                user = await self.repository.add(
                    UserMagicLinkRegister(
                        email=magic_link.email, email_verified_at=datetime.now(UTC)
                    )
                )
            tokens = await service.issue_tokens(user)
            await self.session.commit()
            return tokens
        except Exception:
            await self.session.rollback()
            raise
