from typing import Annotated

import jwt
from fastapi.params import Depends, Query
from fastapi.security import APIKeyCookie
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from loguru import logger

from src.config import setting
from src.database import SessionDep
from src.enums.user_role import UserRole
from src.exceptions.user import AccessDeniedError, InvalidCredentialsError
from src.models import UserORM
from src.repositories.city import CityRepository
from src.repositories.gem_type import GemTypeRepository
from src.repositories.magic_link import MagicLinkRepository
from src.repositories.offer import OfferRepository
from src.repositories.outbox_event import OutBoxEventRepository
from src.repositories.refresh_token import RefreshTokenRepository
from src.repositories.request import RequestRepository
from src.repositories.request_image import RequestImageRepository
from src.repositories.user import UserRepository
from src.schemas.pagination import PaginationParams
from src.schemas.request import RequestFilter
from src.services.admin import AdminService
from src.services.auth.auth import AuthService
from src.services.auth.google import GoogleAuthService
from src.services.auth.magic_link import MagicLinkService
from src.services.auth.tokens import TokenService
from src.services.city import CityService
from src.services.gem_type import GemTypeService
from src.services.offer import OfferService
from src.services.request import RequestServices
from src.services.request_image import RequestImageServices
from src.services.user import UserService
from src.storage.client import S3ClientDep
from src.storage.s3 import S3Storage

cookie_scheme = APIKeyCookie(name="access_token", auto_error=False)
get_refresh_token = APIKeyCookie(name="refresh_token", auto_error=False)


async def get_current_user(service: UserServiceDep, token: TokenDep = None) -> UserORM:
    if not token:
        raise InvalidCredentialsError("You are not authorized")
    try:
        payload = jwt.decode(token, setting.SECRET_KEY, algorithms=[setting.ALGORITHM])
        user_id = payload.get("sub")
        if not isinstance(user_id, str):
            raise InvalidCredentialsError("Invalid token subject")
        user_id = int(user_id)
        if payload.get("type") != "access":
            raise InvalidCredentialsError("Invalid token type")
    except ExpiredSignatureError as exc:
        raise InvalidCredentialsError("Access token has expired") from exc
    except InvalidTokenError as exc:
        raise InvalidCredentialsError("Invalid credentials") from exc
    user = await service.get_user_by_id(user_id=user_id)

    return user


async def get_completed_user(current_user: CurrentUserDep):
    if not current_user.is_profile_completed:
        raise InvalidCredentialsError("Finish filling out your profile to gain access")

    return current_user


async def get_current_admin(current_user: CurrentUserDep) -> UserORM:
    if current_user.role != UserRole.ADMIN:
        logger.warning(
            "Admin access denied: user_id={}, role={}",
            current_user.id,
            current_user.role,
        )
        raise AccessDeniedError("Y  ou do not have sufficient permissions")
    return current_user


async def get_city_service(session: SessionDep):
    repository = CityRepository(session)
    service = CityService(repository=repository, session=session)
    return service


async def get_gem_type_service(session: SessionDep):
    repository = GemTypeRepository(session)
    service = GemTypeService(repository=repository, session=session)
    return service


async def get_request_service(session: SessionDep):
    repository = RequestRepository(session)
    request_image_repository = RequestImageRepository(session)
    outbox = OutBoxEventRepository(session)
    service = RequestServices(
        repository=repository,
        request_image_repository=request_image_repository,
        outbox=outbox,
        session=session,
    )
    return service


async def get_request_image_service(client: S3ClientDep, session: SessionDep):
    repository = RequestImageRepository(session)
    request_repository = RequestRepository(session)
    s3storage = S3Storage(client=client, bucket_name=setting.S3_BUCKET_NAME)
    service = RequestImageServices(
        repository=repository,
        s3storage=s3storage,
        request_repository=request_repository,
        session=session,
    )
    return service


async def get_offer_service(session: SessionDep):
    repository = OfferRepository(session)
    service = OfferService(repository=repository, session=session)
    return service


async def get_user_service(session: SessionDep, s3storage: S3StorageDep):
    repository = UserRepository(session)
    service = UserService(repository=repository, session=session, s3storage=s3storage)
    return service


async def get_auth_service(session: SessionDep):
    repository = UserRepository(session)
    service = AuthService(
        user_repository=repository,
        session=session,
    )
    return service


async def get_magic_link_service(session: SessionDep):
    repository = MagicLinkRepository(session)
    user_repository = UserRepository(session)
    outbox = OutBoxEventRepository(session)
    service = MagicLinkService(
        magic_link=repository,
        user_repository=user_repository,
        outbox=outbox,
        session=session,
    )
    return service


async def get_google_service(session: SessionDep):
    repository = UserRepository(session)
    service = GoogleAuthService(
        user_repository=repository,
        session=session,
    )
    return service


async def get_token_service(session: SessionDep):
    repository = UserRepository(session)
    refresh_token_repository = RefreshTokenRepository(session)
    service = TokenService(
        user_repository=repository,
        refresh_token_repository=refresh_token_repository,
        session=session,
    )
    return service


async def get_admin_service(session: SessionDep):
    repository = UserRepository(session)
    service = AdminService(user_repository=repository, session=session)
    return service


async def get_s3_storage(client: S3ClientDep):
    s3_storage = S3Storage(client=client, bucket_name=setting.S3_BUCKET_NAME)
    return s3_storage


PaginationDep = Annotated[PaginationParams, Query()]
CurrentUserDep = Annotated[UserORM, Depends(get_current_user)]
CompletedProfileDep = Annotated[UserORM, Depends(get_completed_user)]
AdminDep = Annotated[UserORM, Depends(get_current_admin)]
RequestFilterDep = Annotated[RequestFilter, Query()]
CityServiceDep = Annotated[CityService, Depends(get_city_service)]
GemTypeServiceDep = Annotated[GemTypeService, Depends(get_gem_type_service)]
RequestServiceDep = Annotated[RequestServices, Depends(get_request_service)]
RequestImageServiceDep = Annotated[
    RequestImageServices, Depends(get_request_image_service)
]
OfferServiceDep = Annotated[OfferService, Depends(get_offer_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
MagicLinkServiceDep = Annotated[MagicLinkService, Depends(get_magic_link_service)]
GoogleAuthServiceDep = Annotated[GoogleAuthService, Depends(get_google_service)]
TokenServiceDep = Annotated[TokenService, Depends(get_token_service)]
AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]
TokenDep = Annotated[str | None, Depends(cookie_scheme)]
RefreshTokenDep = Annotated[str | None, Depends(get_refresh_token)]
S3StorageDep = Annotated[S3Storage, Depends(get_s3_storage)]
