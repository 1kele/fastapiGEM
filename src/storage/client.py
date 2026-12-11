from collections.abc import AsyncIterator
from typing import Annotated

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from fastapi import Depends
from types_aiobotocore_s3 import S3Client

from src.config import setting

session = get_session()
config = AioConfig(retries={"mode": "standard", "total_max_attempts": 3})


async def get_s3_client() -> AsyncIterator[S3Client]:
    async with session.create_client(
        "s3",
        aws_access_key_id=setting.S3_ACCESS_KEY,
        aws_secret_access_key=setting.S3_SECRET_KEY,
        endpoint_url=setting.S3_ENDPOINT_URL,
        region_name=setting.S3_REGION,
        config=config,
    ) as client:
        yield client


S3ClientDep = Annotated[S3Client, Depends(get_s3_client)]
