from datetime import UTC, datetime, timedelta

from pydantic import BaseModel, Field

from src.config import setting


class RefreshTokenRequest(BaseModel):
    user_id: int = Field(gt=0)
    token_hash: str
    expires_at: datetime = Field(
        default_factory=lambda: (
            datetime.now(UTC) + timedelta(days=setting.REFRESH_TOKEN_EXPIRE_DAYS)
        )
    )


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
