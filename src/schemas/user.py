from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from src.enums.user_role import UserRole


class UserRequest(BaseModel):
    email: str
    password: str
    city_id: int | None = None
    first_name: str
    last_name: str | None = None
    phone: str | None = None
    date_of_birth: datetime | None = None
    organization: str | None = None
    experience: int | None = None
    address: str | None = None


class UserRequestAdd(BaseModel):
    email: str
    hash_password: str
    city_id: int
    first_name: str
    last_name: str
    phone: str
    date_of_birth: datetime
    organization: str
    experience: int
    address: str


class UserResponseCompletedPublish(BaseModel):
    id: int
    email: str
    city_id: int
    first_name: str
    last_name: str
    phone: str
    date_of_birth: datetime
    organization: str
    experience: int
    address: str
    role: UserRole
    is_profile_completed: bool

    model_config = ConfigDict(from_attributes=True)


class UserResponsePublish(BaseModel):
    id: int
    email: str
    city_id: int | None
    first_name: str | None
    last_name: str | None
    phone: str | None
    date_of_birth: datetime | None
    organization: str | None
    experience: int | None
    address: str | None
    role: UserRole | None
    is_profile_completed: bool | None

    model_config = ConfigDict(from_attributes=True)


class UserResponsePrivate(BaseModel):
    id: int
    city_id: int
    first_name: str
    last_name: str
    date_of_birth: datetime
    organization: str
    experience: int

    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    city_id: int | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    date_of_birth: datetime | None = None
    organization: str | None = None
    experience: int | None = None
    address: str | None = None


class UserRoleUpdate(BaseModel):
    role: UserRole


class UserRoleUpdateResponse(BaseModel):
    id: int
    role: UserRole


class GoogleUserCreate(BaseModel):
    google_id: str
    email: EmailStr
    first_name: str
    last_name: str | None = Field(default=None)
    is_profile_completed: bool = Field(default=False)


class UserPassportPhoto(BaseModel):
    passport_photo_storage_key: str | None
