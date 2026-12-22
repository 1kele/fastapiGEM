from collections.abc import Sequence
from datetime import UTC, datetime

from faststream.kafka import KafkaBroker
from loguru import logger
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.enums.request_sort import RequestSortField
from src.enums.request_status import RequestStatus
from src.enums.sort import Sort
from src.exceptions.base import InvalidStatusTransitionError
from src.exceptions.request import (
    InvalidReferenceError,
    InvalidWeightRangeError,
)
from src.messaging.schemas import RequestCreatedEvent
from src.messaging.topics import KafkaTopic
from src.models import RequestsORM
from src.repositories.outbox_event import OutBoxEventRepository
from src.repositories.request import RequestRepository
from src.repositories.request_image import RequestImageRepository
from src.schemas.outbox import OutBoxEventCreate
from src.schemas.request import (
    ChangeRequestStatus,
    RequestCreateInternal,
    RequestFilter,
    RequestResponse,
    RequestResponseHidden,
    RequestResponsePublic,
    RequestUpdate,
)
from src.schemas.request_image import RequestImageResponse
from src.storage.s3 import S3Storage
from src.utils.request import check_request_ownership


class RequestServices:
    def __init__(
        self,
        repository: RequestRepository,
        request_image_repository: RequestImageRepository,
        outbox: OutBoxEventRepository,
        session: AsyncSession,
    ):
        self.repository = repository
        self.outbox = outbox
        self.request_image_repository = request_image_repository
        self.session = session

    async def cancel_request(self, request_id: int, user_id: int) -> None:
        request = await self.repository.get_request_for_update(request_id=request_id)

        check_request_ownership(request=request, user_id=user_id)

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
        request = await self.repository.get_request_for_update(request_id=request_id)

        check_request_ownership(request=request, user_id=user_id)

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

    async def delete_request(
        self, request_id: int, user_id: int, s3storage: S3Storage
    ) -> None:
        request = await self.repository.get_request_for_update(request_id=request_id)

        check_request_ownership(request=request, user_id=user_id)
        images = await self.request_image_repository.get_all(
            request_id=request_id, offset=0, limit=5
        )
        keys = [image.storage_key for image in images]
        await s3storage.delete_bulk(keys=keys)

        await self.repository.delete(id=request_id)
        await self.session.commit()
        logger.info(
            "Request deleted: request_id={}, by user_id={}, count_images={}",
            request_id,
            user_id,
            len(images),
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

    async def create_request(
        self, data: RequestCreateInternal, creator_email: str, outbox: KafkaBroker
    ) -> RequestsORM:
        try:
            new_request = await self.repository.add(data)
            event = RequestCreatedEvent(email=creator_email, request_id=new_request.id)
            await self.outbox.add(
                OutBoxEventCreate(
                    topic=KafkaTopic.REQUEST_CREATED.value,
                    payload=event.model_dump(mode="json"),
                )
            )
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()

            if getattr(exc.orig, "sqlstate", None) == "23503":
                raise InvalidReferenceError("Invalid input data") from exc

            raise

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
