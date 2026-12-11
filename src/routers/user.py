from fastapi import APIRouter, UploadFile, status

from src.database import SessionDep
from src.depends import CurrentUserDep, UserServiceDep
from src.repositories.user import UserRepository
from src.schemas.user import (
    UserResponsePrivate,
    UserResponsePublish,
    UserUpdate,
)

router = APIRouter(tags=["User"], prefix="/user")


@router.get("/me", response_model=UserResponsePublish)
async def get_me(current_user: CurrentUserDep):
    return current_user


@router.patch("/me", response_model=UserResponsePublish)
async def edit_my_profile(
    data: UserUpdate, current_user: CurrentUserDep, service: UserServiceDep
):
    updated_user = await service.edit_profile(id=current_user.id, data=data)
    return updated_user


@router.post("/me/passport-photo", status_code=status.HTTP_204_NO_CONTENT)
async def upload_passport_photo(
    file: UploadFile, current_user: CurrentUserDep, service: UserServiceDep
):
    await service.upload_passport_photo(photo=file, user_id=current_user.id)


@router.delete("/me/passport-photo", status_code=status.HTTP_204_NO_CONTENT)
async def delete_passport_photo(current_user: CurrentUserDep, service: UserServiceDep):
    await service.delete_passport_photo(user_id=current_user.id)


@router.get("/me/passport-photo")
async def get_my_passport_photo(current_user: CurrentUserDep, service: UserServiceDep):
    return await service.get_my_passport_photo(user=current_user)


@router.get("/{user_id}", response_model=UserResponsePrivate)
async def get_user_by_id(
    user_id: int, current_user: CurrentUserDep, session: SessionDep
):
    return await UserRepository(session).get_or_raise(id=user_id)
