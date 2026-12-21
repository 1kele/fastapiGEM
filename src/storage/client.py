from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from types_aiobotocore_s3 import S3Client


async def get_s3_client(request: Request) -> S3Client:
    return request.app.state.s3_client


S3ClientDep = Annotated[S3Client, Depends(get_s3_client)]
