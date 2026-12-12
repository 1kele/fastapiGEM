from fastapi import APIRouter, Request, Response, status
from fastapi.responses import RedirectResponse

from src.depends import AuthServiceDep, CurrentUserDep, RefreshTokenDep
from src.exceptions.auth import InvalidOAuthStateError
from src.schemas.auth import UserLogin
from src.schemas.user import UserRequest, UserResponsePublish
from src.utils.cookies import set_cookies

router = APIRouter(tags=["Authentication"], prefix="/auth")


@router.post("/registry", response_model=UserResponsePublish)
async def registry(data: UserRequest, service: AuthServiceDep):
    return await service.register(data=data)


@router.post("/login")
async def login(data: UserLogin, response: Response, service: AuthServiceDep):
    tokens = await service.login(data=data)

    set_cookies(tokens=tokens, response=response)

    return {"massage": "Successfully logged in"}


@router.post("/refresh")
async def refresh(
    response: Response, refresh_token: RefreshTokenDep, service: AuthServiceDep
):
    tokens = await service.refresh(refresh_token=refresh_token)

    set_cookies(tokens=tokens, response=response)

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
    response.delete_cookie("refresh_token", path="/auth")


@router.get("/google/url", status_code=status.HTTP_200_OK)
def get_google_oauth_redirect_url(service: AuthServiceDep):
    url, state = service.generate_google_oauth_redirect_url()
    response = RedirectResponse(url=url, status_code=302)
    response.set_cookie(
        key="__Host-oauth_state",
        value=state,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=300,
        path="/",
    )
    return response


@router.get("/google/callback", status_code=status.HTTP_200_OK)
async def handle_code(
    code: str, state: str, request: Request, response: Response, service: AuthServiceDep
):
    if state != request.cookies.get("__Host-oauth_state"):
        raise InvalidOAuthStateError("Invalid OAuth state")
    google_token = await service.exchange_google_code(code=code)
    tokens = await service.google_login(token=google_token)

    set_cookies(tokens=tokens, response=response)

    return {"massage": "Successfully logged in with Google"}
