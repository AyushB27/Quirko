"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.ai.cloudflare import (
    CloudflareAuthError,
    CloudflareConfigurationError,
    CloudflareModelError,
)
from app.ai.provider import build_provider_health
from app.api import router as api_router
from app.api.auth_routes import router as auth_router
from app.config import get_settings
from app.db import create_connection, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    conn = create_connection(settings.db_path)
    try:
        init_db(conn)
    finally:
        conn.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    app.include_router(auth_router)

    @app.exception_handler(CloudflareConfigurationError)
    def handle_cf_config_error(_request: Request, exc: CloudflareConfigurationError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @app.exception_handler(CloudflareAuthError)
    def handle_cf_auth_error(_request: Request, exc: CloudflareAuthError) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    @app.exception_handler(CloudflareModelError)
    def handle_cf_model_error(_request: Request, exc: CloudflareModelError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.get("/health", tags=["system"])
    def health_check() -> dict[str, str]:
        return {"status": "ok", "service": "quirko-api"}

    @app.get("/health/ai", tags=["system"])
    def ai_provider_health(probe: bool = False) -> dict:
        return build_provider_health(get_settings(), probe=probe)

    return app


app = create_app()
