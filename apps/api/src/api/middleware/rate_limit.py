"""Per-tenant rate limiting middleware — Redis-backed, configurable, 429 + Retry-After."""

import hashlib
import time
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from api.errors import error_response

# Paths excluded from rate limiting (health, docs, openapi)
SKIP_PATHS = {"/health", "/docs", "/redoc", "/openapi.json", "/"}


def _extract_api_key(request: Request) -> str | None:
    """Extract API key from Bearer, X-API-Key header, or api_key query param."""
    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        return auth[7:]
    x_api_key = request.headers.get("X-API-Key")
    if x_api_key:
        return x_api_key
    return request.query_params.get("api_key")


def _hash_key(plain: str) -> str:
    """Hash API key for rate limit key (same algo as api_key_service)."""
    return hashlib.sha256(plain.encode()).hexdigest()


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed per-tenant rate limiting. Returns 429 + Retry-After when exceeded."""

    def __init__(self, app, requests_per_minute: int = 1000):
        super().__init__(app)
        self._requests_per_minute = requests_per_minute

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        """Dispatch request with rate limit check."""
        if request.url.path.rstrip("/") in SKIP_PATHS:
            return await call_next(request)

        api_key = _extract_api_key(request)
        if not api_key:
            return await call_next(request)

        redis_client = getattr(request.app.state, "redis", None)
        if not redis_client:
            return await call_next(request)

        key_hash = _hash_key(api_key)
        window = int(time.time() // 60)
        redis_key = f"ratelimit:{key_hash}:{window}"

        try:
            pipe = redis_client.pipeline()
            pipe.incr(redis_key)
            pipe.expire(redis_key, 120)
            results = await pipe.execute()
            count = results[0]
        except Exception:
            return await call_next(request)

        if count > self._requests_per_minute:
            from fastapi.responses import JSONResponse
            return JSONResponse(
                status_code=429,
                content=error_response("rate_limit_exceeded"),
                headers={"Retry-After": "60"},
            )

        return await call_next(request)
