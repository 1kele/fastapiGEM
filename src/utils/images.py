import uuid

import filetype
from loguru import logger

from src.exceptions.request import (
    EmptyImageError,
    LargeImageError,
    UnsupportedImageTypeError,
)


def validate_image(data: bytes, max_size: int, allowed_file_type: set[str]) -> str:
    if not data:
        raise EmptyImageError("File is empty")
    if max_size < len(data):
        logger.info(
            "Image is too large: file_size={} MB",
            (len(data) // (1024 * 1024)),
        )
        raise LargeImageError(
            f"Image is too large. Maximum allowed size is {max_size // (1024 * 1024)} MB."
        )
    kind = filetype.guess(data)
    if kind is None or kind.mime not in allowed_file_type:
        logger.info(
            "Unsupported file type: file_type={}, ",
            kind.mime if kind else "unknown",
        )
        raise UnsupportedImageTypeError("Unsupported file type")

    return kind.mime


def generate_request_image_storage_key(request_id: int) -> str:
    return f"request/{request_id}/image/{uuid.uuid4()}"


def generate_passport_photo_storage_key(user_id: int) -> str:
    return f"users/{user_id}/passport-photo/{uuid.uuid4()}"
