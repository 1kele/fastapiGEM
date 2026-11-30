from time import perf_counter

from loguru import logger
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        start_time = perf_counter()

        response = await call_next(request)
        duration = perf_counter() - start_time
        logger.info(
            "HTTP request: method={}, path={}, status={}, duration={:.3f}s",
            request.method,
            request.url.path,
            response.status_code,
            duration,
        )

        return response
