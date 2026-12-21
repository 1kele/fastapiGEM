import asyncio
import re
import secrets
import urllib.parse
from collections.abc import Mapping
from typing import Any

import aiohttp
from google.auth.transport import requests
from google.oauth2 import id_token
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import setting
from src.exceptions.auth import (
    EmailAlreadyExistsError,
    EmailNotVerifiedError,
    InvalidEmailError,
    InvalidTokenSubjectError,
)
from src.exceptions.user import (
    InvalidCredentialsError,
)
from src.repositories.user import UserRepository
from src.schemas.refresh_token import TokenResponse
from src.schemas.user import GoogleUserCreate
from src.services.auth.tokens import TokenService


class GoogleAuthService:
    def __init__(
        self,
        user_repository: UserRepository,
        session: AsyncSession,
    ):
        self.repository = user_repository
        self.session = session

    @staticmethod
    def generate_google_oauth_redirect_url() -> tuple[str, str]:
        random_state = secrets.token_urlsafe(16)
        query_params = {
            "client_id": setting.OAUTH_GOOGLE_CLIENT_ID,
            "redirect_uri": setting.GOOGLE_REDIRECT_URI,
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

    async def google_login(self, token: str, service: TokenService) -> TokenResponse:
        user_info = await asyncio.to_thread(self.decode_google_token, token)
        email_regex = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

        google_id = user_info.get("sub")
        email = user_info.get("email")
        first_name = user_info.get("given_name")
        family_name = user_info.get("family_name")

        if not isinstance(google_id, str) or not google_id.strip():
            raise InvalidTokenSubjectError("Invalid Google token subject")
        if not isinstance(email, str) or not email_regex.match(email):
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

        tokens = await service.issue_tokens(user)

        await self.session.commit()

        logger.info("Updated refresh token: user_id={}", user.id)

        return tokens
