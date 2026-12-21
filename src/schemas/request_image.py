from pydantic import BaseModel, ConfigDict, Field


class RequestImageCreate(BaseModel):
    request_id: int = Field(gt=0)
    storage_key: str
    position: int = Field(gt=0, le=5)


class RequestImageResponse(BaseModel):
    id: int
    storage_key: str
    position: int = Field(gt=0, le=5)
    model_config = ConfigDict(from_attributes=True)
