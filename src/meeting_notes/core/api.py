"""FastAPI building blocks shared by every service: request IDs, API-key auth, error mapping, health."""

from __future__ import annotations

import secrets
import time
import uuid
from collections.abc import Awaitable, Callable

import structlog
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel

from .config import CoreSettings
from .errors import AppError
from .log import get_logger

log = get_logger(__name__)
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class ErrorBody(BaseModel):
    code: str
    message: str
    request_id: str | None = None
    details: dict[str, object] = {}


class Health(BaseModel):
    status: str
    version: str


def require_api_key(settings: CoreSettings) -> Callable[[str | None], Awaitable[None]]:
    """Dependency: enforce X-API-Key when keys are configured (constant-time comparison)."""
    allowed = [k.get_secret_value() for k in settings.api.api_keys]

    async def _check(key: str | None = Depends(_api_key_header)) -> None:
        if not allowed:
            return
        if not key or not any(secrets.compare_digest(key, a) for a in allowed):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or invalid API key")

    return _check


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def install_common(app: FastAPI, settings: CoreSettings, *, version: str) -> None:
    """Middleware, exception handlers and health endpoints."""
    if settings.api.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.api.cors_origins,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    @app.middleware("http")
    async def request_context(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request.state.request_id = rid
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=rid, path=request.url.path, method=request.method)
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        log.info("http.request", status=response.status_code, ms=int((time.perf_counter() - start) * 1000))
        return response

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError) -> JSONResponse:
        log.warning("app.error", code=exc.code, error=exc.message)
        body = ErrorBody(code=exc.code, message=exc.message, request_id=_request_id(request), details=exc.details)
        return JSONResponse(body.model_dump(), status_code=exc.http_status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        body = ErrorBody(
            code="invalid_request",
            message="Request validation failed",
            request_id=_request_id(request),
            details={"errors": exc.errors()},
        )
        return JSONResponse(body.model_dump(mode="json"), status_code=422)

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        log.exception("app.unhandled")
        body = ErrorBody(code="internal_error", message="Internal server error", request_id=_request_id(request))
        return JSONResponse(body.model_dump(), status_code=500)

    health = APIRouter(tags=["health"])

    @health.get("/healthz", response_model=Health, summary="Liveness probe")
    async def healthz() -> Health:
        return Health(status="ok", version=version)

    app.include_router(health)
