from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.verify import router as verify_router
from app.core.config import get_settings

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

if settings.allowed_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )

app.include_router(verify_router, prefix="/api/v1", tags=["verification"])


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
