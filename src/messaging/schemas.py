from pydantic import BaseModel


class RequestCreatedEvent(BaseModel):
    email: str
    request_id: int


class MagicLinkRequestedEvent(BaseModel):
    email: str
    link: str
