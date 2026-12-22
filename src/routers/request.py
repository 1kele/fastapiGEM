from typing import Annotated

from fastapi import APIRouter, File, UploadFile, status

from src.depends import (
    CompletedProfileDep,
    CurrentUserDep,
    PaginationDep,
    RequestFilterDep,
    RequestImageServiceDep,
    RequestServiceDep,
    S3StorageDep,
)
from src.enums.request_sort import RequestSortField
from src.enums.sort import Sort
from src.messaging.app import KafkaBrokerClientDep
from src.schemas.request import (
    RequestCreate,
    RequestCreateInternal,
    RequestResponse,
    RequestResponsePublic,
    RequestUpdate,
)

router = APIRouter(tags=["Request"], prefix="/requests")


# Авторизация
@router.post("/", response_model=RequestResponsePublic)
async def create_request(
    data: RequestCreate,
    current_user: CompletedProfileDep,
    outbox: KafkaBrokerClientDep,
    service: RequestServiceDep,
):
    return await service.create_request(
        data=RequestCreateInternal(**data.model_dump(), creator_id=current_user.id),
        outbox=outbox,
        creator_email=current_user.email,
    )


@router.post("/{request_id}/images")
async def upload_images(
    request_id: int,
    images: Annotated[list[UploadFile], File()],
    current_user: CompletedProfileDep,
    service: RequestImageServiceDep,
):
    await service.upload_images(
        files=images, request_id=request_id, user_id=current_user.id
    )
    return {"message": "Successfully added images"}


@router.delete(
    "/{request_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_image(
    request_id: int,
    image_id: int,
    current_user: CompletedProfileDep,
    service: RequestImageServiceDep,
):
    await service.delete_image(
        request_id=request_id, user_id=current_user.id, image_id=image_id
    )


@router.get("/", response_model=list[RequestResponse])
async def get_requests(
    current_user: CurrentUserDep,
    service: RequestServiceDep,
    pagination: PaginationDep,
    filters: RequestFilterDep,
    sort_by: RequestSortField | None = None,
    sort: Sort | None = None,
):
    return await service.get_requests_filter_by(
        filters=filters,
        sort_by=sort_by,
        sort=sort,
        offset=pagination.offset,
        limit=pagination.limit,
    )


# Авторизация
@router.get("/my", response_model=list[RequestResponse])
async def get_my_requests(
    current_user: CurrentUserDep, pagination: PaginationDep, service: RequestServiceDep
):
    return await service.get_my_requests(
        current_user_id=current_user.id,
        offset=pagination.offset,
        limit=pagination.limit,
    )


@router.get("/{request_id}", response_model=RequestResponse)
async def get_requests_by_id(
    request_id: int, service: RequestServiceDep, current_user: CurrentUserDep
):
    return await service.get_requests_by_id(request_id=request_id)


# Авторизация(проверка владельца)
@router.patch("/{request_id}", response_model=RequestResponsePublic)
async def update_request(
    request_id: int,
    data: RequestUpdate,
    current_user: CompletedProfileDep,
    service: RequestServiceDep,
):
    return await service.update_request(
        request_id=request_id, data=data, user_id=current_user.id
    )


# Авторизация
@router.patch("/{request_id}/cancel", status_code=status.HTTP_200_OK)
async def cancelled_request(
    request_id: int, current_user: CompletedProfileDep, service: RequestServiceDep
):
    await service.cancel_request(request_id=request_id, user_id=current_user.id)


# Авторизация(проверка владельца)
@router.delete("/{request_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_request(
    request_id: int,
    current_user: CompletedProfileDep,
    service: RequestServiceDep,
    s3_service: S3StorageDep,
):
    await service.delete_request(
        request_id=request_id, user_id=current_user.id, s3storage=s3_service
    )
