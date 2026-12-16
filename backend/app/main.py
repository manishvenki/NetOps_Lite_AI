import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    ai_incidents,
    analytics,
    auth,
    copilot,
    health,
    incidents,
    knowledge,
    logs,
    reports,
    settings as settings_route,
    users,
)
from app.core.config import get_settings
from app.core.database import db_manager
from app.core.logging_config import configure_logging
from app.core.rate_limit import RateLimitMiddleware

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    if db_manager.db is None:
        await db_manager.connect()
    logger.info("%s API started in '%s' mode", settings.app_name, settings.app_env)
    yield
    await db_manager.disconnect()
    logger.info("%s API shut down cleanly", settings.app_name)


def create_app(enable_rate_limit: bool = True) -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.app_name} API",
        description=(
            "Enterprise AI-Powered IT Operations & Incident Intelligence Platform. "
            "Covers IT incident lifecycle management, deterministic & ML log intelligence, "
            "RAG troubleshooting knowledge assistant, evidence-based root cause analysis, "
            "IT operations copilot, operational analytics, and PDF reporting."
        ),
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    if enable_rate_limit:
        app.add_middleware(
            RateLimitMiddleware,
            max_requests_per_minute=settings.rate_limit_requests_per_minute,
        )

    @app.middleware("http")
    async def request_context_and_security_headers(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())[:12]
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        logger.info(
            "HTTP %s %s -> %s (%.2fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={
                "request_id": req_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Request validation failed",
                "errors": [
                    {
                        "field": ".".join(str(loc) for loc in err["loc"]),
                        "message": err["msg"],
                    }
                    for err in exc.errors()
                ],
            },
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled server exception on %s: %s", request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An internal server error occurred. Please check server logs."},
        )

    prefix = settings.api_prefix
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(users.router, prefix=prefix)
    app.include_router(incidents.router, prefix=prefix)
    app.include_router(ai_incidents.router, prefix=prefix)
    app.include_router(logs.router, prefix=prefix)
    app.include_router(knowledge.router, prefix=prefix)
    app.include_router(copilot.router, prefix=prefix)
    app.include_router(analytics.router, prefix=prefix)
    app.include_router(reports.router, prefix=prefix)
    app.include_router(settings_route.router, prefix=prefix)

    return app


app = create_app()
