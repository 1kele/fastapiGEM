from fastapi import APIRouter

from src.depends import (
    CompletedProfileDep,
    CurrentUserDep,
    OfferServiceDep,
    PaginationDep,
)
from src.schemas.offer import (
    OfferCreateInternal,
    OfferRequest,
    OfferResponse,
    OfferStatusResponse,
    OfferUpdate,
)

request_offer_router = APIRouter(tags=["Offer"])
router = APIRouter(tags=["Offer"], prefix="/offers")


# Авторизация
@request_offer_router.post(
    "/requests/{request_id}/offers", response_model=OfferResponse
)
async def create_offer(
    data: OfferRequest,
    request_id: int,
    current_user: CompletedProfileDep,
    service: OfferServiceDep,
):
    new_offer = await service.create_offer(
        request_id=request_id,
        data=OfferCreateInternal(
            **data.model_dump(), request_id=request_id, seller_id=current_user.id
        ),
    )
    return new_offer


@request_offer_router.get(
    "/requests/{request_id}/offers", response_model=list[OfferResponse]
)
async def get_offer_by_request_id(
    request_id: int,
    pagination: PaginationDep,
    service: OfferServiceDep,
    current_user: CurrentUserDep,
):
    return await service.get_offer_by_request_id(
        request_id=request_id, offset=pagination.offset, limit=pagination.limit
    )


# Авторизация
@router.get("/my", response_model=list[OfferResponse])
async def get_my_offers(
    service: OfferServiceDep,
    current_user: CompletedProfileDep,
    pagination: PaginationDep,
):
    return await service.get_my_offers(
        current_user_id=current_user.id,
        offset=pagination.offset,
        limit=pagination.limit,
    )


@router.get("/{offer_id}", response_model=OfferResponse)
async def get_offer_by_id(
    offer_id: int, service: OfferServiceDep, current_user: CurrentUserDep
):
    return await service.get_offer_by_id(offer_id=offer_id)


# Авторизация(проверка что это предложение у конкретного пользователя)
@router.patch("/{offer_id}", response_model=OfferResponse)
async def update_offer(
    offer_id: int,
    data: OfferUpdate,
    current_user: CompletedProfileDep,
    service: OfferServiceDep,
):
    return await service.update_offer(
        offer_id=offer_id, data=data, user_id=current_user.id
    )


# Авторизация(проверка что это запрос у конкретного пользователя)
# request_creator_id это пользователь кому пришел офер
@router.patch("/{offer_id}/accept", response_model=OfferStatusResponse)
async def accept_offer(
    offer_id: int, current_user: CompletedProfileDep, service: OfferServiceDep
):
    return await service.accept_offer(
        offer_id=offer_id, request_creator_id=current_user.id
    )


# Авторизация(проверка что это запрос у конкретного пользователя)
@router.patch("/{offer_id}/reject", response_model=OfferStatusResponse)
async def reject_offer(
    offer_id: int, current_user: CompletedProfileDep, service: OfferServiceDep
):
    return await service.reject_offer(
        offer_id=offer_id, request_creator_id=current_user.id
    )


# Авторизация(проверка что это запрос у конкретного пользователя)
@router.patch("/{offer_id}/withdraw", response_model=OfferStatusResponse)
async def withdraw_offer(
    offer_id: int, current_user: CompletedProfileDep, service: OfferServiceDep
):
    return await service.withdraw_offer(
        offer_id=offer_id, request_creator_id=current_user.id
    )
