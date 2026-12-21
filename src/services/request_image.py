import filetype
from fastapi import UploadFile
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.exceptions.base import NotFoundError
from src.exceptions.request import ImageLimitExceededError
from src.repositories.request import RequestRepository
from src.repositories.request_image import RequestImageRepository
from src.schemas.request_image import RequestImageCreate
from src.storage.s3 import S3Storage
from src.utils.images import generate_request_image_storage_key, validate_image
from src.utils.request import check_request_ownership


class RequestImageServices:
    def __init__(
        self,
        repository: RequestImageRepository,
        request_repository: RequestRepository,
        s3storage: S3Storage,
        session: AsyncSession,
    ):
        self.repository = repository
        self.request_repository = request_repository
        self.s3storage = s3storage
        self.session = session
        self.MAX_IMAGES = 5
        self.MAX_SIZE = 5 * 1024 * 1024
        self.ALLOWED_FILE_TYPES = {"image/jpeg", "image/png", "image/webp"}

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
            validate_image(
                data=data,
                max_size=self.MAX_SIZE,
                allowed_file_type=self.ALLOWED_FILE_TYPES,
            )
            await file.seek(0)
        try:
            request = await self.request_repository.get_request_for_update(
                request_id=request_id
            )
            if not request:
                raise NotFoundError("Request not found")

            check_request_ownership(request=request, user_id=user_id)

            (
                count_images,
                max_position,
            ) = await self.repository.get_request_images_stats(request_id=request_id)

            if count_images + len(files) > self.MAX_IMAGES:
                raise ImageLimitExceededError(
                    f"Maximum {self.MAX_IMAGES} images allowed per request"
                )

            for index, file in enumerate(files, start=max_position + 1):
                data = await file.read()
                kind = filetype.guess(data)
                key = generate_request_image_storage_key(request_id)

                await self.s3storage.upload(key=key, data=data, content_type=kind.mime)
                uploaded_keys.append(key)
                await self.repository.add(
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

    async def delete_image(self, request_id: int, user_id: int, image_id: int) -> None:
        request = await self.request_repository.get_request_for_update(
            request_id=request_id
        )

        check_request_ownership(request=request, user_id=user_id)

        image = await self.repository.delete(id=image_id)
        await self.s3storage.delete(key=image.storage_key)
        await self.session.commit()

        logger.warning(
            "Delete request images: request_id={}, image_id={}, user_id={}",
            request_id,
            image_id,
            user_id,
        )
