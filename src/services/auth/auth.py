import asyncio

from loguru import logger
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions.base import NotFoundError
from src.exceptions.user import (
    AlreadyExistsError,
    InvalidCredentialsError,
    UserNotExistsError,
    WrongPasswordError,
)
from src.models import UserORM
from src.repositories.user import UserRepository
from src.schemas.auth import UserLogin
from src.schemas.refresh_token import TokenResponse
from src.schemas.user import UserRequest, UserRequestAdd
from src.services.auth.tokens import TokenService
from src.utils.profiles import check_profile_complete


class AuthService:
    def __init__(
        self,
        user_repository: UserRepository,
        session: AsyncSession,
    ):
        self.repository = user_repository
        self.session = session
        self.password_hash = PasswordHash.recommended()

    def _get_password_hash(self, password) -> str:
        return self.password_hash.hash(password)

    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return self.password_hash.verify(plain_password, hashed_password)

    async def register(self, data: UserRequest) -> UserORM:
        hashed_password = await asyncio.to_thread(
            self._get_password_hash, data.password
        )

        try:
            new_user = await self.repository.add(
                UserRequestAdd(
                    **data.model_dump(exclude={"password"}),
                    hash_password=hashed_password,
                )
            )
            new_user.is_profile_completed = check_profile_complete(new_user)
            await self.session.commit()
            await self.session.refresh(new_user)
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

    async def login(self, data: UserLogin, service: TokenService) -> TokenResponse:
        try:
            user = await self.repository.get_or_raise(email=data.email)
        except NotFoundError:
            logger.info("User with this email doesn't exist")
            raise UserNotExistsError("User with this email doesn't exist")

        if user.hash_password is None:
            raise InvalidCredentialsError("Invalid credentials")

        if not await asyncio.to_thread(
            self._verify_password, data.password, user.hash_password
        ):
            logger.debug("Wrong password for account: email={}", data.email)
            raise WrongPasswordError("Wrong password")

        tokens = await service.issue_tokens(user)

        await self.session.commit()

        logger.info("Create new refresh token: user_id={}", user.id)

        return tokens
