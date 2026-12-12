from botocore.exceptions import (
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    ReadTimeoutError,
)
from fastapi import UploadFile
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions.base import NotFoundError
from src.models import UserORM
from src.repositories.user import UserRepository
from src.schemas.user import UserUpdate
from src.storage.s3 import S3Storage
from src.utils.images import generate_passport_photo_storage_key, validate_image
from src.utils.profiles import check_profile_complete


class UserService:
    REQUIRED_PROFILE_FIELDS = (
        "first_name",
        "last_name",
        "phone",
        "date_of_birth",
        "city_id",
        "organization",
        "experience",
        "address",
    )

    def __init__(
        self, repository: UserRepository, s3storage: S3Storage, session: AsyncSession
    ):
        self.repository = repository
        self.session = session
        self.s3storage = s3storage
        self.MAX_SIZE = 10 * 1024 * 1024
        self.ALLOWED_FILE_TYPES = {"image/jpeg", "image/png"}
        self.MAX_ATTEMPTS = 3
        self.RETRYABLE_EXCEPTIONS = (
            EndpointConnectionError,
            ConnectTimeoutError,
            ReadTimeoutError,
            ConnectionClosedError,
        )

    async def get_user_by_id(self, user_id: int) -> UserORM:
        return await self.repository.get_or_raise(id=user_id)

    async def edit_profile(self, id: int, data: UserUpdate) -> UserORM:
        updated_user = await self.repository.update(id=id, data=data)
        updated_user.is_profile_completed = check_profile_complete(user=updated_user)

        await self.session.commit()
        await self.session.refresh(updated_user)

        logger.info("Updated profile: user_id={}", id)

        return updated_user

    async def upload_passport_photo(self, photo: UploadFile, user_id: int):
        data = await photo.read(self.MAX_SIZE + 1)
        kind = validate_image(
            data=data, max_size=self.MAX_SIZE, allowed_file_type=self.ALLOWED_FILE_TYPES
        )
        key = generate_passport_photo_storage_key(user_id)

        try:
            user = await self.repository.get_user_for_update(user_id=user_id)
            old_key = user.passport_photo_storage_key
            await self.s3storage.upload(key=key, data=data, content_type=kind)
            user.passport_photo_storage_key = key
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            try:
                await self.s3storage.delete(key=key)
            except Exception:  # noqa: BLE001
                logger.exception(
                    "Cannot delete passport photo: user_id={}, storage_key={}",
                    user_id,
                    key,
                )

            logger.warning(
                "Cannot upload passport photo: user_id={}, storage_key={}",
                user_id,
                key,
            )
            raise

        if old_key:
            try:
                await self.s3storage.delete(key=old_key)
            except Exception:  # noqa: BLE001
                logger.exception(
                    "Cannot delete old passport photo: user_id={}, storage_key={}",
                    user_id,
                    old_key,
                )

    async def delete_passport_photo(self, user_id: int) -> None:
        try:
            user = await self.repository.get_user_for_update(user_id=user_id)
            storage_key = user.passport_photo_storage_key
            if storage_key is None:
                raise NotFoundError("Passport photo not found")
            user.passport_photo_storage_key = None
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            logger.warning("Cannot delete storage_key: user_id={}", user_id)
            raise

        try:
            await self.s3storage.delete(key=storage_key)
        except Exception:
            logger.warning("Cannot delete passport photo: storage_key={}", storage_key)
            raise

    async def get_my_passport_photo(self, user: UserORM):
        if user.passport_photo_storage_key is None:
            raise NotFoundError("Storage key not found")

        return await self.s3storage.generate_presigned_url(
            key=user.passport_photo_storage_key
        )
