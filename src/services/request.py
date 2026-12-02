from collections.abc import Sequence
from datetime import UTC, datetime

from loguru import logger

from src.enums.request_sort import RequestSortField
from src.enums.request_status import RequestStatus
from src.enums.sort import Sort
from src.exceptions.base import InvalidStatusTransitionError, PermissionDeniedError
from src.exceptions.request import InvalidWeightRangeError
from src.models import RequestsORM
from src.schemas.request import (
    ChangeRequestStatus,
    RequestCreateInternal,
    RequestFilter,
    RequestResponse,
    RequestResponseHidden,
    RequestUpdate,
)


class RequestServices:
    def __init__(self, repository, session):
        self.repository = repository
        self.session = session

    async def _check_request_ownership(
        self, request_id: int, user_id: int
    ) -> RequestsORM:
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
        request = await self._check_request_ownership(request_id, user_id)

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
        await self._check_request_ownership(request_id=request_id, user_id=user_id)
        await self.repository.delete(id=request_id)
        await self.session.commit()
        logger.info(
            "Request deleted: request_id={}, by user_id={}", request_id, user_id
        )

    @staticmethod
    def _validate_request_visibility(
        request: RequestsORM,
    ) -> RequestResponseHidden | RequestResponse:
        return (
            RequestResponseHidden.model_validate(request)
            if request.is_profile_hidden
            else RequestResponse.model_validate(request)
        )

    async def get_requests_filter_by(
        self,
        filters: RequestFilter,
        sort_by: RequestSortField | None,
        sort: Sort | None,
        offset: int,
        limit: int,
    ) -> list[RequestResponse | RequestResponseHidden]:
        get_requests = await self.repository.get_filter_by(
            filters=filters,
            sort_by=sort_by,
            sort=sort,
            offset=offset,
            limit=limit,
        )

        result = [
            RequestServices._validate_request_visibility(request)
            for request in get_requests
        ]

        return result

    async def get_requests_by_id(
        self, request_id: int
    ) -> RequestResponse | RequestResponseHidden:
        request = await self.repository.get_or_raise(id=request_id)
        return self._validate_request_visibility(request)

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
    ) -> Sequence[RequestsORM]:
        return await self.repository.get_all(
            creator_id=current_user_id, offset=offset, limit=limit
        )
