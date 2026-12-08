import asyncio
import hashlib
import re
import secrets
import urllib.parse
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import aiohttp
import jwt
from google.auth.transport import requests
from google.oauth2 import id_token
from loguru import logger
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError

from src.config import setting
from src.exceptions.auth import (
    EmailAlreadyExistsError,
    EmailNotVerifiedError,
    InvalidEmailError,
    InvalidRefreshTokenError,
    InvalidTokenSubjectError,
)
from src.exceptions.base import NotFoundError
from src.exceptions.user import (
    AlreadyExistsError,
    InvalidCredentialsError,
    UserNotExistsError,
    WrongPasswordError,
)
from src.models import UserORM
from src.schemas.auth import UserLogin
from src.schemas.refresh_token import RefreshTokenRequest, TokenResponse
from src.schemas.user import GoogleUserCreate, UserRequest, UserRequestAdd
from src.utils.profile import check_profile_complete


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

    async def _issue_tokens(self, user: UserORM) -> TokenResponse:
        access_token = self.create_access_token(user)
        refresh_token = self._create_refresh_token()
        hash_refresh_token = self._create_hash_refresh_token(refresh_token)

        await self.refresh_token_repository.add(
            RefreshTokenRequest(user_id=user.id, token_hash=hash_refresh_token)
        )

        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    async def register(self, data: UserRequest) -> UserORM:
        hashed_password = self._get_password_hash(data.password)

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

    async def login(self, data: UserLogin) -> TokenResponse:
        try:
            user = await self.repository.get_or_raise(email=data.email)
        except NotFoundError:
            logger.info("User with this email doesn't exist")
            raise UserNotExistsError("User with this email doesn't exist")

        if not self._verify_password(data.password, user.hash_password):
            logger.debug("Wrong password for account: email={}", data.email)
            raise WrongPasswordError("Wrong password")

        tokens = await self._issue_tokens(user)

        await self.session.commit()

        logger.info("Create new refresh token: user_id={}", user.id)

        return tokens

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

        tokens = await self._issue_tokens(user)

        token_info.revoked_at = datetime.now(UTC)

        await self.session.commit()

        logger.info("Updated refresh token: user_id={}", user.id)

        return tokens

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

    @staticmethod
    def generate_google_oauth_redirect_url() -> tuple[str, str]:
        random_state = secrets.token_urlsafe(16)
        query_params = {
            "client_id": setting.OAUTH_GOOGLE_CLIENT_ID,
            "redirect_uri": "http://localhost:8000/auth/google/callback",
            "response_type": "code",
            "scope": "openid profile email",
            "state": random_state,
        }

        query_string = urllib.parse.urlencode(
            query_params, quote_via=urllib.parse.quote
        )
        base_url = "https://accounts.google.com/o/oauth2/v2/auth"
        return f"{base_url}?{query_string}", random_state

    @staticmethod
    def decode_google_token(data: str) -> Mapping[str, Any]:
        user_info = id_token.verify_oauth2_token(
            id_token=data,
            request=requests.Request(),
            audience=setting.OAUTH_GOOGLE_CLIENT_ID,
        )

        return user_info

    @staticmethod
    async def exchange_google_code(code: str) -> str:
        redirect_google_url = setting.GOOGLE_TOKEN_URL

        async with (
            aiohttp.ClientSession() as session,
            session.post(
                url=redirect_google_url,
                data={
                    "client_id": setting.OAUTH_GOOGLE_CLIENT_ID,
                    "client_secret": setting.OAUTH_GOOGLE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": setting.GOOGLE_REDIRECT_URI,
                },
            ) as response,
        ):
            if response.status != 200:
                logger.warning("Google authentication failed")
                raise InvalidCredentialsError(
                    "Google authentication failed: status={}", response.status
                )

            data = await response.json()

        google_token = data.get("id_token")
        if not isinstance(google_token, str) or not google_token.strip():
            raise InvalidTokenSubjectError("Google ID token is missing")

        return google_token

    async def google_login(self, token: str) -> TokenResponse:
        user_info = await asyncio.to_thread(self.decode_google_token, token)
        EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

        google_id = user_info.get("sub")
        email = user_info.get("email")
        first_name = user_info.get("given_name")
        family_name = user_info.get("family_name")

        if not isinstance(google_id, str) or not google_id.strip():
            raise InvalidTokenSubjectError("Invalid Google token subject")
        if not isinstance(email, str) or not EMAIL_REGEX.match(email):
            raise InvalidEmailError("Invalid Email")
        if not isinstance(first_name, str) or not first_name.strip():
            raise InvalidCredentialsError("Google profile name is missing or invalid")
        if not user_info.get("email_verified"):
            raise EmailNotVerifiedError("Google email is not verified")

        user = await self.repository.get(google_id=google_id)

        if not user:
            unique_email = await self.repository.get(email=email)
            if unique_email:
                raise EmailAlreadyExistsError("User with this email already exist")

            user = await self.repository.add(
                GoogleUserCreate.model_validate(
                    {
                        "google_id": google_id,
                        "email": email,
                        "first_name": first_name,
                        "last_name": family_name,
                        "is_profile_completed": False,
                    }
                )
            )

        tokens = await self._issue_tokens(user)

        await self.session.commit()

        logger.info("Updated refresh token: user_id={}", user.id)

        return tokens
