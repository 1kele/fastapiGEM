import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

import filetype
from fastapi import UploadFile
from loguru import logger

from src.enums.request_sort import RequestSortField
from src.enums.request_status import RequestStatus
from src.enums.sort import Sort
from src.exceptions.base import (
    InvalidStatusTransitionError,
    NotFoundError,
    PermissionDeniedError,
)
from src.exceptions.request import (
    EmptyImageError,
    ImageLimitExceededError,
    InvalidWeightRangeError,
    LargeImageError,
    UnsupportedImageTypeError,
)
from src.models import RequestsORM
from src.schemas.request import (
    ChangeRequestStatus,
    RequestCreateInternal,
    RequestFilter,
    RequestResponse,
    RequestResponseHidden,
    RequestResponsePublic,
    RequestUpdate,
)
from src.schemas.request_image import RequestImageCreate, RequestImageResponse


class RequestServices:
    def __init__(self, repository, request_image_repository, s3storage, session):
        self.repository = repository
        self.request_image_repository = request_image_repository
        self.s3storage = s3storage
        self.session = session
        self.MAX_IMAGES = 5
        self.MAX_SIZE = 5 * 1024 * 1024
        self.ALLOWED_FILE_TYPES = {"image/jpeg", "image/png", "image/webp"}

    async def _check_request_ownership(
        self, request_id: int, user_id: int, for_update: bool = False
    ) -> RequestsORM:
        if for_update:
            request = await self.repository.get_request_for_update(
                request_id=request_id
            )
        else:
            request = await self.repository.get_or_raise(id=request_id)

        if request.creator_id != user_id:
            logger.warning(
                "Request access denied: request_id={}, actor_id={}, request_owner_id={}",
                request_id,
                user_id,
                request.creator_id,
            )
            raise PermissionDeniedError("You cannot edit another request")

        return request

    async def cancel_request(self, request_id: int, user_id: int) -> None:
        request = await self._check_request_ownership(
            request_id=request_id, user_id=user_id
        )

        if request.status != RequestStatus.CREATED:
            logger.info(
                "Request cancelling rejected: request_id={}, current_status={}, actor_id={}",
                request_id,
                request.status,
                user_id,
            )
            raise InvalidStatusTransitionError(
                f"Cannot cancel request with status {request.status}"
            )

        await self.repository.update(
            id=request_id, data=ChangeRequestStatus(status=RequestStatus.CANCELLED)
        )
        await self.session.commit()
        logger.info(
            "Request cancelled: request_id={}, by user_id={}", request_id, user_id
        )

    async def update_request(
        self, request_id: int, data: RequestUpdate, user_id: int
    ) -> RequestsORM:
        request = await self._check_request_ownership(
            request_id=request_id, user_id=user_id
        )
        new_min = data.weight_min if data.weight_min is not None else request.weight_min
        new_max = data.weight_max if data.weight_max is not None else request.weight_max

        if new_min > new_max:
            raise InvalidWeightRangeError("Minimum weight cannot exceed maximum weight")

        result = await self.repository.update(id=request_id, data=data)
        await self.session.commit()
        logger.info(
            "Request updated: request_id={}, user_id={}, fields={}",
            request_id,
            user_id,
            sorted(data.model_fields_set),
        )

        return result

    async def delete_request(self, request_id: int, user_id: int) -> None:
        await self._check_request_ownership(
            request_id=request_id, user_id=user_id, for_update=True
        )
        images = await self.request_image_repository.get_all(
            request_id=request_id, offset=0, limit=5
        )
        keys = [image.storage_key for image in images]
        await self.s3storage.delete_bulk(keys=keys)
        await self.repository.delete(id=request_id)
        await self.session.commit()
        logger.info(
            "Request deleted: request_id={}, by user_id={}, count_images={}",
            request_id,
            user_id,
            len(keys),
        )

    @staticmethod
    def _validate_request_visibility(
        request: RequestsORM,
    ) -> RequestResponseHidden | RequestResponsePublic:
        return (
            RequestResponseHidden.model_validate(request)
            if request.is_profile_hidden
            else RequestResponsePublic.model_validate(request)
        )

    async def get_requests_filter_by(
        self,
        filters: RequestFilter,
        sort_by: RequestSortField | None,
        sort: Sort | None,
        offset: int,
        limit: int,
    ) -> list[RequestResponse]:
        get_requests = await self.repository.get_filter_by(
            filters=filters,
            sort_by=sort_by,
            sort=sort,
            offset=offset,
            limit=limit,
        )
        result = []

        for request in get_requests:
            validated_request = self._validate_request_visibility(request)
            result.append(
                RequestResponse(
                    **validated_request.model_dump(),
                    images=[
                        RequestImageResponse.model_validate(image)
                        for image in request.images
                    ],
                )
            )

        return result

    async def get_requests_by_id(self, request_id: int) -> RequestResponse:
        request = await self.repository.get_or_raise(id=request_id)
        request_images = await self.request_image_repository.get_all(
            request_id=request_id, offset=0, limit=5
        )
        validated_request = self._validate_request_visibility(request)

        return RequestResponse(
            **validated_request.model_dump(),
            images=[
                RequestImageResponse.model_validate(image) for image in request_images
            ],
        )

    async def set_request_expired(self) -> int:
        current_time = datetime.now(UTC)
        result = await self.repository.set_expire_status(current_time=current_time)
        await self.session.commit()

        return result.rowcount

    async def create_request(self, data: RequestCreateInternal) -> RequestsORM:
        new_request = await self.repository.add(data)
        await self.session.commit()
        logger.info(
            "Request created: request_id={}, creator_id={}",
            new_request.id,
            new_request.creator_id,
        )
        return new_request

    async def get_my_requests(
        self, current_user_id: int, limit: int, offset: int
    ) -> Sequence[RequestResponse]:
        get_requests = await self.repository.get_my_requests(
            creator_id=current_user_id, offset=offset, limit=limit
        )

        result = []
        for request in get_requests:
            result.append(
                RequestResponse(
                    **RequestResponsePublic.model_validate(request).model_dump(),
                    images=[
                        RequestImageResponse.model_validate(image)
                        for image in request.images
                    ],
                )
            )

        return result

    def validate_image(self, data: bytes):
        if not data:
            raise EmptyImageError("File is empty")
        if self.MAX_SIZE < len(data):
            logger.info(
                "Image is too large: file_size={} MB",
                (len(data) // (1024 * 1024)),
            )
            raise LargeImageError(
                f"Image is too large. Maximum allowed size is {self.MAX_SIZE // (1024 * 1024)} MB."
            )
        kind = filetype.guess(data)
        if kind is None or kind.mime not in self.ALLOWED_FILE_TYPES:
            logger.info(
                "Unsupported file type: file_type={}, ",
                kind.mime if kind else "unknown",
            )
            raise UnsupportedImageTypeError("Unsupported file type")

    async def upload_images(
        self, files: list[UploadFile], request_id: int, user_id: int
    ) -> None:
        uploaded_keys: list[str] = []
        if len(files) > self.MAX_IMAGES:
            raise ImageLimitExceededError(
                f"Too many images uploaded. Maximum allowed is {self.MAX_IMAGES}"
            )
        for file in files:
            data = await file.read(self.MAX_SIZE + 1)
            self.validate_image(data)
            await file.seek(0)
        try:
            request = await self.repository.get_request_for_update(
                request_id=request_id
            )
            if not request:
                raise NotFoundError("Request not found")

            await self._check_request_ownership(request_id=request_id, user_id=user_id)
            (
                count_images,
                max_position,
            ) = await self.request_image_repository.get_request_images_stats(
                request_id=request_id
            )

            if count_images + len(files) > self.MAX_IMAGES:
                raise ImageLimitExceededError(
                    f"Maximum {self.MAX_IMAGES} images allowed per request"
                )

            for index, file in enumerate(files, start=max_position + 1):
                data = await file.read()
                kind = filetype.guess(data)
                key = f"request/{request_id}/image/{uuid.uuid4()}"

                await self.s3storage.upload(key=key, data=data, content_type=kind.mime)
                uploaded_keys.append(key)
                await self.request_image_repository.add(
                    RequestImageCreate(
                        request_id=request_id, storage_key=key, position=index
                    )
                )
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            for key in uploaded_keys:
                try:
                    await self.s3storage.delete(key=key)
                except Exception:  # noqa: BLE001
                    logger.exception(
                        "Couldn't delete images: request_id={}, storage_key={}",
                        request_id,
                        key,
                    )

            logger.warning(
                "Couldn't upload images: request_id={}, count_images={}",
                request_id,
                len(files),
            )
            raise

    async def delete_image(self, request_id: int, user_id: int, image_id: int):
        await self._check_request_ownership(request_id=request_id, user_id=user_id)

        image = await self.request_image_repository.delete(id=image_id)
        await self.s3storage.delete(key=image.storage_key)
        await self.session.commit()

        logger.warning(
            "Delete request images: request_id={}, image_id={}, user_id={}",
            request_id,
            image_id,
            user_id,
        )
