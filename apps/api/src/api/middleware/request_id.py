"""Request ID and basic HTTP metrics middleware."""

import time
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from utils.logging import get_logger, reset_request_id, set_request_id

REQUEST_ID_HEADER = "X-Request-ID"

logger = get_logger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Attach a request id to logs/responses and collect simple metrics."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Dispatch request with request id context."""
        request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid4())
        request.state.request_id = request_id
        token = set_request_id(request_id)
        started = time.perf_counter()
        metrics = _metrics(request)
        metrics["requests_total"] += 1

        try:
            response = await call_next(request)
        except Exception:
            metrics["errors_total"] += 1
            logger.exception(
                "Unhandled request error",
                extra={"path": request.url.path, "method": request.method},
            )
            raise
        finally:
            reset_request_id(token)

        elapsed_ms = (time.perf_counter() - started) * 1000
        status_code = str(response.status_code)
        metrics["responses_total"][status_code] = (
            metrics["responses_total"].get(status_code, 0) + 1
        )
        response.headers[REQUEST_ID_HEADER] = request_id
        logger.info(
            "HTTP request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round(elapsed_ms, 2),
            },
        )
        return response


def _metrics(request: Request) -> dict:
    """Return process-local metrics storage."""
    if not hasattr(request.app.state, "metrics"):
        request.app.state.metrics = {
            "requests_total": 0,
            "responses_total": {},
            "errors_total": 0,
        }
    return request.app.state.metrics
