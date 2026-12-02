from fastapi import APIRouter, Response

from src.depends import AuthServiceDep, CurrentUserDep
from src.schemas.auth import UserLogin
from src.schemas.user import UserRequest, UserResponsePublish

router = APIRouter(tags=["Authentication"], prefix="/auth")


@router.post("/registry", response_model=UserResponsePublish)
async def registry(data: UserRequest, service: AuthServiceDep):
    return await service.register(data=data)


@router.post("/login")
async def login(data: UserLogin, response: Response, service: AuthServiceDep):
    access_token = await service.login(data=data)

    response.set_cookie(
        key="access_token",
        value=str(access_token.access_token),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=1800,
    )

    return {"massage": "Successfully logged in"}


@router.post("/logout")
async def logout(current_user: CurrentUserDep, response: Response):
    response.delete_cookie("access_token")
    return {"massage": "Successfully logged out"}
