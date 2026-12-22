from contextlib import AsyncExitStack, asynccontextmanager

from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from fastapi import FastAPI

from src.config import setting
from src.exception_handlers import app_error_handler
from src.exceptions.base import AppError
from src.logging_setup import setup_logging
from src.messaging.broker import broker
from src.middlewares.logging import LoggingMiddleware
from src.routers.admin import router as admin_router
from src.routers.auth import router as auth_router
from src.routers.city import router as city_router
from src.routers.gem_type import router as gem_type_router
from src.routers.offer import request_offer_router
from src.routers.offer import router as offer_router
from src.routers.request import router as request_router
from src.routers.user import router as user_router

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    session = get_session()
    config = AioConfig(retries={"mode": "standard", "total_max_attempts": 3})
    async with AsyncExitStack() as stack:
        client = await stack.enter_async_context(
            session.create_client(
                "s3",
                aws_access_key_id=setting.S3_ACCESS_KEY,
                aws_secret_access_key=setting.S3_SECRET_KEY,
                endpoint_url=setting.S3_ENDPOINT_URL,
                region_name=setting.S3_REGION,
                config=config,
            )
        )
        await broker.start()
        stack.push_async_callback(broker.stop)
        app.state.s3_client = client
        app.state.kafka_broker = broker

        yield


app = FastAPI(lifespan=lifespan)

app.add_exception_handler(AppError, app_error_handler)
app.add_middleware(LoggingMiddleware)

app.include_router(gem_type_router)
app.include_router(request_router)
app.include_router(city_router)
app.include_router(request_offer_router)
app.include_router(offer_router)
app.include_router(user_router)
app.include_router(auth_router)
app.include_router(admin_router)
