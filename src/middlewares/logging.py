from time import perf_counter

from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from src.database import db_query_count


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        token = db_query_count.set({"count": 0})
        start_time = perf_counter()
        response = await call_next(request)
        counter = db_query_count.get()
        count = counter["count"] if counter else 0
        duration = perf_counter() - start_time
        logger.info(
            "HTTP request: method={}, path={}, status={}, duration={:.3f}, sql queries={}",
            request.method,
            request.url.path,
            response.status_code,
            duration,
            count,
        )
        db_query_count.reset(token)

        return response
