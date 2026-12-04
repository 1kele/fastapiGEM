from fastapi import APIRouter, Response, status

from src.depends import AuthServiceDep, CurrentUserDep, RefreshTokenDep
from src.schemas.auth import UserLogin
from src.schemas.user import UserRequest, UserResponsePublish

router = APIRouter(tags=["Authentication"], prefix="/auth")


@router.post("/registry", response_model=UserResponsePublish)
async def registry(data: UserRequest, service: AuthServiceDep):
    return await service.register(data=data)


@router.post("/login")
async def login(data: UserLogin, response: Response, service: AuthServiceDep):
    token = await service.login(data=data)

    response.set_cookie(
        key="access_token",
        value=str(token.access_token),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=1800,
    )
    response.set_cookie(
        key="refresh_token",
        value=str(token.refresh_token),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
    )

    return {"massage": "Successfully logged in"}


@router.post("/refresh")
async def refresh(
    response: Response, refresh_token: RefreshTokenDep, service: AuthServiceDep
):
    token = await service.refresh(refresh_token=refresh_token)

    response.set_cookie(
        key="access_token",
        value=str(token.access_token),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=1800,
    )

    response.set_cookie(
        key="refresh_token",
        value=str(token.refresh_token),
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
    )

    return {"massage": "Successfully updated"}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    current_user: CurrentUserDep,
    service: AuthServiceDep,
    refresh_token: RefreshTokenDep,
    response: Response,
):
    if refresh_token:
        await service.logout(refresh_token=refresh_token)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return {"massage": "Successfully logged out"}
