from fastapi import FastAPI

from src.exception_handlers import app_error_handler
from src.exceptions.base import AppError
from src.logging_setup import setup_logging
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

app = FastAPI()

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
