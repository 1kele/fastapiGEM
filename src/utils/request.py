from loguru import logger

from src.exceptions.base import PermissionDeniedError
from src.models import RequestsORM


def check_request_ownership(request: RequestsORM, user_id: int) -> None:
    if request.creator_id != user_id:
        logger.warning(
            "Request access denied: request_id={}, actor_id={}, request_owner_id={}",
            request.id,
            user_id,
            request.creator_id,
        )
        raise PermissionDeniedError("You cannot edit another request")
