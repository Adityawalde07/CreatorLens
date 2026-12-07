"""Consistent RFC-7807 style problem-details exceptions and FastAPI handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Base domain exception mapped to a consistent problem-details JSON response."""

    status_code: int = 400
    error_code: str = "bad_request"
    title: str = "Bad Request"

    def __init__(
        self,
        detail: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        title: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        if title is not None:
            self.title = title
        self.extra = extra or {}


class UnauthorizedError(AppError):
    status_code = 401
    error_code = "unauthorized"
    title = "Unauthorized"


class ForbiddenError(AppError):
    status_code = 403
    error_code = "forbidden"
    title = "Forbidden"


class NotFoundError(AppError):
    status_code = 404
    error_code = "not_found"
    title = "Not Found"


class ConflictError(AppError):
    status_code = 409
    error_code = "conflict"
    title = "Conflict"


class RateLimitError(AppError):
    status_code = 429
    error_code = "rate_limited"
    title = "Too Many Requests"


class QuotaExceededError(AppError):
    status_code = 429
    error_code = "quota_exceeded"
    title = "Quota Exceeded"


class ExternalServiceError(AppError):
    status_code = 502
    error_code = "external_service_error"
    title = "External Service Error"


def problem_response(
    *,
    status_code: int,
    title: str,
    detail: str,
    code: str,
    instance: str,
    extra: dict[str, Any] | None = None,
) -> JSONResponse:
    """Build a uniform problem-details JSON response."""
    body: dict[str, Any] = {
        "type": f"https://creatorlens.local/errors/{code}",
        "title": title,
        "status": status_code,
        "detail": detail,
        "code": code,
        "instance": instance,
    }
    if extra:
        body["extra"] = extra
    return JSONResponse(
        status_code=status_code,
        content=body,
        media_type="application/problem+json",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Attach global problem-details handlers to the FastAPI instance."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        return problem_response(
            status_code=exc.status_code,
            title=exc.title,
            detail=exc.detail,
            code=exc.error_code,
            instance=str(request.url.path),
            extra=exc.extra,
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return problem_response(
            status_code=exc.status_code,
            title="HTTP Error",
            detail=str(exc.detail),
            code=f"http_{exc.status_code}",
            instance=str(request.url.path),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return problem_response(
            status_code=422,
            title="Validation Error",
            detail="One or more request fields failed validation.",
            code="validation_error",
            instance=str(request.url.path),
            extra={"errors": exc.errors()},
        )
