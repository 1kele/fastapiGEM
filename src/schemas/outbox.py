from typing import Any

from pydantic import BaseModel


class OutBoxEventCreate(BaseModel):
    topic: str
    payload: dict[str, Any]
