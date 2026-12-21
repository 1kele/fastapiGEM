from fastapi import Request
from fastapi.responses import JSONResponse
from loguru import logger

from src.exceptions.base import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
)
from src.exceptions.request import BusinessValidationError

ERROR_STATUS_MAP = {
    NotFoundError: 404,
    PermissionDeniedError: 403,
    ConflictError: 409,
    BusinessValidationError: 422,
    AuthenticationError: 401,
}


async def app_error_handler(request: Request, exc: Exception) -> JSONResponse:
    for error_type, status_code in ERROR_STATUS_MAP.items():
        if isinstance(exc, error_type):
            return JSONResponse(status_code=status_code, content={"detail": str(exc)})
    logger.opt(exception=exc).error(
        "Unhandled application error: method={}, path={}",
        request.method,
        request.url.path,
    )
    return JSONResponse(status_code=500, content={"detail": str(exc)})
