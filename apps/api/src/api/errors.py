"""Error handling and standard error response format per contracts/rest-api.md."""

from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse


ERROR_CODES = {
    "invalid_customer": "Customer not found",
    "invalid_meter": "Meter not found",
    "duplicate_event": "Event already processed",
    "rate_limit_exceeded": "Rate limit exceeded",
    "unauthorized": "Invalid or missing API key",
    "not_found": "Resource not found",
}


def error_response(code: str, message: str | None = None, details: dict[str, Any] | None = None) -> dict:
    """Build standard error response."""
    return {
        "error": {
            "code": code,
            "message": message or ERROR_CODES.get(code, "Unknown error"),
            "details": details or {},
        }
    }


class APIError(HTTPException):
    """API error with standard format."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(
            status_code=status_code,
            detail=error_response(code, message, details),
        )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Convert HTTPException to standard error format."""
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response("unknown", str(exc.detail)),
    )
