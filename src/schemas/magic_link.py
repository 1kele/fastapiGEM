from datetime import datetime, timedelta

from pydantic import BaseModel, Field

from src.config import setting


class MagicTokenRequest(BaseModel):
    email: str
    token_hash: str
    expires_at: datetime | None = Field(
        default_factory=lambda: (
            datetime.now() + timedelta(minutes=setting.MAGIC_LINK_EXPIRE_MINUTES)
        )
    )
