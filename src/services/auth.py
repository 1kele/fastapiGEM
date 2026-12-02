from datetime import UTC, datetime, timedelta

import jwt
from loguru import logger
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError

from src.config import setting
from src.exceptions.base import NotFoundError
from src.exceptions.user import (
    AlreadyExistsError,
    UserNotExistsError,
    WrongPasswordError,
)
from src.models import UserORM
from src.schemas.auth import TokenResponse, UserLogin
from src.schemas.user import UserRequest, UserRequestAdd


class AuthService:
    def __init__(self, user_repository, session):
        self.user_repository = user_repository
        self.session = session
        self.password_hash = PasswordHash.recommended()

    @staticmethod
    def create_access_token(user: UserORM) -> str:
        payload = {
            "sub": str(user.id),
            "role": str(user.role),
            "type": "access",
            "exp": datetime.now(UTC)
            + timedelta(minutes=setting.ACCESS_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.now(UTC),
        }

        token = jwt.encode(payload, setting.SECRET_KEY, algorithm=setting.ALGORITHM)
        return token

    def _get_password_hash(self, password) -> str:
        return self.password_hash.hash(password)

    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self.password_hash.verify(plain_password, hashed_password)

    async def register(self, data: UserRequest) -> UserORM:
        hashed_password = self._get_password_hash(data.password)

        try:
            new_user = await self.user_repository.add(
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
            user = await self.user_repository.get_or_raise(email=data.email)
        except NotFoundError:
            logger.info("User with this email doesn't exist")
            raise UserNotExistsError("User with this email doesn't exist")

        if not self._verify_password(data.password, user.hash_password):
            logger.debug("Wrong password for account: email={}", data.email)
            raise WrongPasswordError("Wrong password")

        access_token = self.create_access_token(user)

        return TokenResponse(access_token=access_token)
