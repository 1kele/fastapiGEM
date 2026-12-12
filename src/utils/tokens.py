import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt

from src.config import setting
from src.models import UserORM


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


def create_refresh_token() -> str:
    return secrets.token_urlsafe(32)


def create_hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
