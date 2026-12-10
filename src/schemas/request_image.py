from pydantic import BaseModel, Field


class RequestImageCreate(BaseModel):
    request_id: int = Field(gt=0)
    storage_key: str
    position: int = Field(gt=0, le=5)


class RequestImageResponse(RequestImageCreate):
    id: int
