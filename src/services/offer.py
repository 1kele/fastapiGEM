from collections.abc import Sequence
from datetime import UTC, datetime

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.enums.offer_status import OfferStatus
from src.enums.request_status import RequestStatus
from src.exceptions.base import InvalidStatusTransitionError, PermissionDeniedError
from src.exceptions.request import RequestExpiredError
from src.models import OfferORM
from src.repositories.offer import OfferRepository
from src.repositories.request import RequestRepository
from src.schemas.offer import OfferCreateInternal, OfferStatusChange, OfferUpdate


class OfferService:
    @staticmethod
    async def create_offer(
        request_id: int, data: OfferCreateInternal, session: AsyncSession
    ) -> OfferORM:
        request = await RequestRepository(session).get_or_raise(id=request_id)

        expires_at = request.expires_at

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)

        if request.status != RequestStatus.CREATED.value:
            raise InvalidStatusTransitionError("Request is not active")
        if expires_at <= datetime.now(UTC):
            raise RequestExpiredError("Request has expired")

        new_offer = await OfferRepository(session).add(data)

        await session.commit()
        logger.info(
            "Offer created: offer_id={}, creator_id={}", new_offer.id, data.seller_id
        )

        return new_offer

    @staticmethod
    async def get_offer_by_request_id(
        request_id: int, offset: int, limit: int, session: AsyncSession
    ) -> Sequence[OfferORM]:
        return await OfferRepository(session).get_all(
            request_id=request_id, offset=offset, limit=limit
        )

    @staticmethod
    async def get_my_offers(
        current_user_id: int, offset: int, limit: int, session: AsyncSession
    ) -> Sequence[OfferORM]:
        return await OfferRepository(session).get_all(
            seller_id=current_user_id, offset=offset, limit=limit
        )

    @staticmethod
    async def get_offer_by_id(offer_id: int, session: AsyncSession) -> OfferORM:
        return await OfferRepository(session).get_or_raise(id=offer_id)

    @staticmethod
    async def update_offer(
        offer_id: int, data: OfferUpdate, user_id: int, session: AsyncSession
    ) -> OfferORM:
        offer = await OfferRepository(session).get_or_raise(id=offer_id)

        if offer.seller_id != user_id:
            logger.warning(
                "Offer access denied: offer_id={}, actor_id={}, offer_owner_id={}",
                offer_id,
                user_id,
                offer.seller_id,
            )
            raise PermissionDeniedError("You can not edit offer that are not your own")
        if offer.status != OfferStatus.PENDING:
            logger.info(
                "Offer update rejected: offer_id={}, actor_id={}, current_status={}",
                offer_id,
                offer.seller_id,
                offer.status,
            )
            raise InvalidStatusTransitionError(
                "You can not edit offer that is not in pending status"
            )

        updated_offer = await OfferRepository(session).update(id=offer_id, data=data)
        await session.commit()
        logger.info(
            "Offer updated: offer_id={}, user_id={}, fields={}",
            offer_id,
            user_id,
            sorted(data.model_fields_set),
        )
        return updated_offer

    @staticmethod
    async def _check_offer_transition(
        offer_id: int,
        request_creator_id: int,
        target_status: OfferStatus,
        session: AsyncSession,
    ) -> OfferORM:
        offer = await OfferRepository(session).get_or_raise(id=offer_id)
        request = await OfferRepository(session).get_request_from_offer(
            offer_id=offer_id
        )

        expected_owner_id = (
            offer.seller_id
            if target_status == OfferStatus.WITHDRAWN
            else request.creator_id
        )

        if expected_owner_id != request_creator_id:
            logger.warning(
                "Offer status change denied: offer_id={}, actor_id={}, request_creator_id={}, target_status={}",
                offer_id,
                request_creator_id,
                request.creator_id,
                target_status.value,
            )
            raise PermissionDeniedError(
                f"You cannot {target_status.value} another seller's offer"
            )

        if request.status != RequestStatus.CREATED:
            logger.info(
                "Offer status change rejected: offer_id={}, request_id={}, request_status={}, actor_id={}, target_status={}",
                offer_id,
                request.id,
                request.status,
                request_creator_id,
                target_status.value,
            )
            raise InvalidStatusTransitionError(
                f"You cannot {target_status.value} request with status {request.status}"
            )

        if offer.status != OfferStatus.PENDING:
            logger.info(
                "Offer status change rejected: offer_id={}, actor_id={}, current_status={}, target_status={}",
                offer_id,
                offer.seller_id,
                offer.status,
                target_status.value,
            )
            raise InvalidStatusTransitionError(
                f"You cannot {target_status.value} offer with status {offer.status.value}"
            )

        updated_offer = await OfferRepository(session).update(
            id=offer_id, data=OfferStatusChange(status=target_status)
        )

        return updated_offer

    @staticmethod
    async def accept_offer(
        offer_id: int, request_creator_id: int, session: AsyncSession
    ) -> OfferORM:
        accepted_offer = await OfferService._check_offer_transition(
            offer_id=offer_id,
            request_creator_id=request_creator_id,
            target_status=OfferStatus.ACCEPTED,
            session=session,
        )
        await session.commit()
        logger.info(
            "Offer accepted: offer_id={}, by user_id={}", offer_id, request_creator_id
        )
        return accepted_offer

    @staticmethod
    async def reject_offer(
        offer_id: int, request_creator_id: int, session: AsyncSession
    ) -> OfferORM:
        rejected_offer = await OfferService._check_offer_transition(
            offer_id=offer_id,
            request_creator_id=request_creator_id,
            target_status=OfferStatus.REJECTED,
            session=session,
        )
        await session.commit()
        logger.info(
            "Offer rejected: offer_id={}, by user_id={}", offer_id, request_creator_id
        )

        return rejected_offer

    @staticmethod
    async def withdraw_offer(
        offer_id: int, request_creator_id: int, session: AsyncSession
    ) -> OfferORM:
        withdraw_offer = await OfferService._check_offer_transition(
            offer_id=offer_id,
            request_creator_id=request_creator_id,
            target_status=OfferStatus.WITHDRAWN,
            session=session,
        )
        await session.commit()
        logger.info(
            "Offer withdrawn: offer_id={}, by user_id={}", offer_id, request_creator_id
        )

        return withdraw_offer
