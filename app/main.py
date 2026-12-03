"""HTTP skeleton. Liveness does not touch the database.

Responses carry ``X-Request-ID``. ``/health`` and ``/ready`` keep their bodies.
Paths under ``/v1`` use the V1 ErrorBody for 400, 401, 403, 404, 409,
and for an unhandled 500.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.assignment_pilot import router as assignment_pilot_router
from app.auth import require_workload_credential
from app.config import database_url
from app.credentials import WorkloadSubject
from app.db import database_ready
from app.domain.errors import DomainContractError
from app.errors import current_request_id, is_v1_path, v1_error_response
from app.logging_config import configure_logging
from app.portal import router as portal_router
from app.request_id import RequestIdMiddleware

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    configure_logging()
    application = FastAPI(title="GMV Foundation", version="0.1.0")
    application.add_middleware(RequestIdMiddleware)
    application.add_exception_handler(StarletteHTTPException, _http_error)
    application.add_exception_handler(RequestValidationError, _validation_error)
    application.add_exception_handler(DomainContractError, _domain_error)
    application.include_router(portal_router)
    if os.environ.get("GMV_ASSIGNMENT_PILOT_ENABLED") == "1":
        application.include_router(assignment_pilot_router)

    @application.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @application.get("/ready", response_model=None)
    def ready() -> JSONResponse:
        configured_url = database_url()
        if configured_url is None:
            logger.warning(
                "database readiness check failed",
                extra={"error_type": "MissingDatabaseURL"},
            )
            return _unavailable()
        if not database_ready(configured_url):
            return _unavailable()
        return JSONResponse(status_code=200, content={"status": "ok"})

    @application.get("/v1/whoami")
    def whoami(
        subject: Annotated[WorkloadSubject, Depends(require_workload_credential)],
    ) -> dict[str, str]:
        return {"identity_id": str(subject.identity_id), "kind": subject.kind}

    application.mount(
        "/portal",
        PortalStaticFiles(directory=_portal_web_dir(), html=True),
        name="portal-web",
    )
    return application


# Same policy as the HTML meta CSP, plus frame-ancestors (meta cannot set that).
PORTAL_CSP = (
    "default-src 'self'; style-src 'self'; script-src 'none'; connect-src 'none'; "
    "img-src 'self'; font-src 'none'; object-src 'none'; base-uri 'self'; "
    "form-action 'none'; frame-ancestors 'none'"
)


def _portal_web_dir() -> Path:
    path = Path(__file__).resolve().parent.parent / "web"
    if not path.is_dir():
        raise RuntimeError(f"portal static files missing: {path}")
    return path


class PortalStaticFiles(StaticFiles):
    """Static portal files with browser isolation headers on every response."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers["Content-Security-Policy"] = PORTAL_CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        return response


async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Map FastAPI request validation under ``/v1`` onto ErrorBody 400."""
    if is_v1_path(request.url.path):
        request_id = current_request_id()
        if request_id is not None:
            body = v1_error_response(400, request_id)
            if body is not None:
                return body
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


async def _domain_error(request: Request, exc: DomainContractError) -> JSONResponse:
    """Map a domain contract error under ``/v1`` onto ErrorBody."""
    if is_v1_path(request.url.path):
        request_id = current_request_id()
        if request_id is not None:
            body = v1_error_response(
                exc.http_status,
                request_id,
                code=exc.code.value,
                message=str(exc) or None,
            )
            if body is not None:
                return body
    return JSONResponse(status_code=exc.http_status, content={"detail": str(exc)})


async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Map selected ``/v1`` statuses onto ErrorBody. Other paths stay as they were."""
    if is_v1_path(request.url.path):
        request_id = current_request_id()
        if request_id is not None:
            body = v1_error_response(exc.status_code, request_id, exc.headers)
            if body is not None:
                return body
    headers = exc.headers if exc.headers else None
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=headers,
    )


def _unavailable() -> JSONResponse:
    return JSONResponse(status_code=503, content={"status": "unavailable"})


app = create_app()
