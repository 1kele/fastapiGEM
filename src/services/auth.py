import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from loguru import logger
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError

from src.config import setting
from src.exceptions.auth import InvalidRefreshTokenError
from src.exceptions.base import NotFoundError
from src.exceptions.user import (
    AlreadyExistsError,
    UserNotExistsError,
    WrongPasswordError,
)
from src.models import UserORM
from src.schemas.auth import UserLogin
from src.schemas.refresh_token import RefreshTokenRequest, TokenResponse
from src.schemas.user import UserRequest, UserRequestAdd


class AuthService:
    def __init__(self, user_repository, refresh_token_repository, session):
        self.repository = user_repository
        self.refresh_token_repository = refresh_token_repository
        self.session = session
        self.password_hash = PasswordHash.recommended()

    @staticmethod
    def create_access_token(user: UserORM) -> str:
        payload = {
            "sub": str(user.id),
            "role": str(user.role.value),
            "type": "access",
            "exp": datetime.now(UTC)
            + timedelta(minutes=setting.ACCESS_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.now(UTC),
            "jti": str(uuid4()),
        }

        token = jwt.encode(payload, setting.SECRET_KEY, algorithm=setting.ALGORITHM)
        return token

    @staticmethod
    def _create_refresh_token() -> str:
        return secrets.token_urlsafe(32)

    @staticmethod
    def _create_hash_refresh_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def _get_password_hash(self, password) -> str:
        return self.password_hash.hash(password)

    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self.password_hash.verify(plain_password, hashed_password)

    async def register(self, data: UserRequest) -> UserORM:
        hashed_password = self._get_password_hash(data.password)

        try:
            new_user = await self.repository.add(
                UserRequestAdd(
                    **data.model_dump(exclude={"password"}),
                    hash_password=hashed_password,
                )
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            if getattr(exc.orig, "sqlstate", None) == "23505":
                logger.info("User with this email or phone already exists")
                raise AlreadyExistsError(
                    "User with these email or phone already exists"
                ) from exc
            raise

        logger.info("User registered: user_id={}", new_user.id)
        return new_user

    async def login(self, data: UserLogin) -> TokenResponse:
        try:
            user = await self.repository.get_or_raise(email=data.email)
        except NotFoundError:
            logger.info("User with this email doesn't exist")
            raise UserNotExistsError("User with this email doesn't exist")

        if not self._verify_password(data.password, user.hash_password):
            logger.debug("Wrong password for account: email={}", data.email)
            raise WrongPasswordError("Wrong password")

        access_token = self.create_access_token(user)
        refresh_token = self._create_refresh_token()
        hash_token = self._create_hash_refresh_token(refresh_token)

        token = await self.refresh_token_repository.add(
            RefreshTokenRequest(user_id=user.id, token_hash=hash_token)
        )
        await self.session.commit()
        logger.info("Create new refresh token: user_id={}", token.user_id)

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def refresh(self, refresh_token: str | None) -> TokenResponse:
        if not refresh_token:
            raise InvalidRefreshTokenError("Refresh token is missing")

        hash_refresh_token = self._create_hash_refresh_token(refresh_token)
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

        access_token = self.create_access_token(user)
        new_refresh_token = self._create_refresh_token()
        hash_token = self._create_hash_refresh_token(new_refresh_token)

        token_info.revoked_at = datetime.now(UTC)
        new_token_record = await self.refresh_token_repository.add(
            RefreshTokenRequest(user_id=token_info.user_id, token_hash=hash_token)
        )
        await self.session.commit()
        logger.info("Updated refresh token: user_id={}", new_token_record.user_id)

        return TokenResponse(access_token=access_token, refresh_token=new_refresh_token)

    async def logout(self, refresh_token: str):
        hash_refresh_token = self._create_hash_refresh_token(refresh_token)
        token_info = await self.refresh_token_repository.get_token(
            token_hash=hash_refresh_token
        )

        token_info.revoked_at = datetime.now(UTC)
        await self.session.commit()
        logger.info(
            "Successfully revoked refresh token: token_id={}, user_id={}",
            token_info.id,
            token_info.user_id,
        )
