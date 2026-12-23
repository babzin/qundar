import asyncio
import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.evidence import router as evidence_router
from app.api.v1.investigations import router as investigations_router
from app.api.v1.sources import router as sources_router
from app.api.v1.verify import router as verify_router
from app.core.config import get_settings
from app.core.security import InMemorySlidingWindowLimiter

logger = logging.getLogger(__name__)
settings = get_settings()

is_production = settings.environment.lower() == "production"

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Qundar claim-verification API.",
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
    openapi_url=None if is_production else "/openapi.json",
)
app.state.rate_limiter = InMemorySlidingWindowLimiter(
    max_keys=settings.rate_limit_max_clients
)
app.state.investigation_semaphore = asyncio.Semaphore(
    settings.max_concurrent_investigations
)


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    """Enforce request size and attach request/security/rate-limit headers."""
    request_id = uuid4().hex
    request.state.request_id = request_id
    response = None

    if request.method in {"POST", "PUT", "PATCH"}:
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                declared_length = int(content_length)
            except ValueError:
                response = JSONResponse(
                    status_code=400,
                    content={
                        "error": {
                            "code": "invalid_content_length",
                            "message": "The request Content-Length header is invalid.",
                            "details": None,
                        },
                        "request_id": request_id,
                    },
                )
            else:
                if declared_length > settings.max_request_body_bytes:
                    response = JSONResponse(
                        status_code=413,
                        content={
                            "error": {
                                "code": "request_too_large",
                                "message": "The request body exceeds the configured size limit.",
                                "details": None,
                            },
                            "request_id": request_id,
                        },
                    )

        if response is None:
            body = bytearray()
            async for chunk in request.stream():
                if len(body) + len(chunk) > settings.max_request_body_bytes:
                    response = JSONResponse(
                        status_code=413,
                        content={
                            "error": {
                                "code": "request_too_large",
                                "message": "The request body exceeds the configured size limit.",
                                "details": None,
                            },
                            "request_id": request_id,
                        },
                    )
                    break
                body.extend(chunk)

            if response is None:
                body_bytes = bytes(body)
                delivered = False

                async def receive_body():
                    nonlocal delivered
                    if delivered:
                        return {"type": "http.request", "body": b"", "more_body": False}
                    delivered = True
                    return {"type": "http.request", "body": body_bytes, "more_body": False}

                request._receive = receive_body

    if response is None:
        response = await call_next(request)

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Robots-Tag"] = "noindex"
    for name, value in getattr(request.state, "rate_limit_headers", {}).items():
        response.headers[name] = value
    if is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unavailable")


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Do not echo submitted values: they may contain private text or URLs.
    details = [
        {
            "location": ".".join(str(part) for part in error.get("loc", [])),
            "message": str(error.get("msg", "Invalid value.")),
            "type": str(error.get("type", "value_error")),
        }
        for error in exc.errors()
    ]
    request_id = _request_id(request)
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "invalid_request",
                "message": "Request validation failed.",
                "details": details,
            },
            "request_id": request_id,
        },
    )


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    message = exc.detail if isinstance(exc.detail, str) else "Request could not be completed."
    request_id = _request_id(request)
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={
            "error": {
                "code": "http_error",
                "message": message,
                "details": None,
            },
            "request_id": request_id,
        },
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    request_id = _request_id(request)
    logger.exception("Unhandled request failure; request_id=%s", request_id)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_error",
                "message": "An unexpected error occurred. Please try again later.",
                "details": None,
            },
            "request_id": request_id,
        },
    )


if settings.allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

app.include_router(verify_router, prefix="/api/v1", tags=["verification"])
app.include_router(investigations_router, prefix="/api/v1", tags=["investigations"])
app.include_router(sources_router, prefix="/api/v1", tags=["sources"])
app.include_router(evidence_router, prefix="/api/v1", tags=["evidence"])


@app.get("/", tags=["system"])
async def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "running",
    }


@app.get("/healthz", tags=["system"])
async def health_check() -> dict[str, str]:
    """Liveness check; does not claim database or external-service readiness."""
    return {"status": "ok"}


@app.get("/api/v1/health", tags=["system"])
async def api_health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }
