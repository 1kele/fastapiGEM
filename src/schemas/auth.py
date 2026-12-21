from datetime import datetime

from pydantic import BaseModel


class UserLogin(BaseModel):
    email: str
    password: str


class UserMagicLinkRegister(BaseModel):
    email: str
    email_verified_at: datetime
