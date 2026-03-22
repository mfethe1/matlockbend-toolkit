"""
FastAPI Application Factory
Enterprise-grade API with full middleware stack.
"""

from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from jiraflow.api.middleware.errors import setup_error_handlers
from jiraflow.api.routes import (
    api_keys_router,
    auth_router,
    billing_router,
    dashboard_router,
    health_router,
    integrations_router,
    organizations_router,
    tickets_router,
    triage_router,
    webhooks_router,
    promotions_router,
    workflows_router,
    memu_router,
)
from jiraflow.api.routes.batch import router as batch_router
from jiraflow.api.routes.reports import router as reports_router
from jiraflow.core.config import settings

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """Application lifespan handler with proper initialization and cleanup."""
    import asyncio

    # Startup
    logger.info(
        "Starting JiraFlow Agent",
        version=settings.app_version,
        environment=settings.environment,
    )

    # Apply billing plan overrides from environment variables *before* starting workers.
    # Some workers may reference billing plan config during import/startup.
    try:
        from jiraflow.billing.models import apply_plan_overrides

        apply_plan_overrides(settings.billing)
        logger.info("billing_plan_overrides_applied")
    except Exception as e:
        logger.warning("billing_plan_overrides_failed", error=str(e))

    # Define initialization tasks to run in parallel
    async def init_database() -> None:
        """Initialize database connection pool."""
        try:
            from jiraflow.core.database import db

            db.init(
                settings.database.url.get_secret_value(),
                pool_size=settings.database.pool_size,
                max_overflow=settings.database.max_overflow,
                pool_timeout=settings.database.pool_timeout,
                pool_recycle=settings.database.pool_recycle,
                echo=settings.debug,
            )
            logger.info("database_connection_pool_initialized")
        except (ImportError, AttributeError, ValueError, TypeError) as e:
            logger.error("database_initialization_failed", error=str(e))
            raise RuntimeError(f"Failed to initialize database: {e}") from e

    async def init_redis() -> None:
        """Initialize Redis connection."""
        try:
            from jiraflow.core.cache import cache

            cache.init(
                settings.redis.url.get_secret_value(), max_connections=settings.redis.max_connections
            )
            logger.info("redis_connection_initialized")
        except Exception as e:
            logger.warning("redis_initialization_warning", error=str(e))
            # Redis is optional for many operations, so don't fail startup

    async def init_workers() -> None:
        """Start background workers."""
        try:
            from jiraflow.worker.queue import start_workers

            await start_workers()
            logger.info("background_workers_started")
        except Exception as e:
            logger.warning("background_workers_startup_warning", error=str(e))

    # Run initialization tasks in parallel for faster cold start.
    # NOTE: Database initialization is critical. Redis/workers are best-effort.
    results = await asyncio.gather(
        init_database(),
        init_redis(),
        init_workers(),
        return_exceptions=True,
    )

    db_result, redis_result, workers_result = results

    # Fail fast if DB init failed (otherwise we start a "healthy" API that can't serve requests).
    if isinstance(db_result, Exception):
        logger.error("database_initialization_failed_fatal", error=str(db_result))
        raise db_result

    # Log non-critical init failures for visibility.
    if isinstance(redis_result, Exception):
        logger.warning("redis_initialization_failed", error=str(redis_result))
    if isinstance(workers_result, Exception):
        logger.warning("workers_initialization_failed", error=str(workers_result))

    # (billing_plan_overrides applied earlier during startup)

    def missing_webhook_secrets() -> list[str]:
        missing: list[str] = []
        if settings.github.webhook_secret is None:
            missing.append("GITHUB_WEBHOOK_SECRET")
        if settings.jira.webhook_secret is None:
            missing.append("JIRA_WEBHOOK_SECRET")
        return missing

    # Validate webhook secrets in production
    if settings.environment == "production":
        missing_secrets = missing_webhook_secrets()

        if missing_secrets:
            error_msg = (
                "Production environment requires webhook secrets to be configured. "
                f"Missing: {', '.join(missing_secrets)}. "
                "Webhook endpoints will reject all requests without proper signatures."
            )
            logger.error(
                "webhook_secrets_not_configured",
                environment=settings.environment,
                missing_secrets=missing_secrets,
            )

            if settings.allow_insecure_webhooks:
                logger.warning(
                    "continuing_without_webhook_secrets_due_to_allow_insecure_webhooks",
                    environment=settings.environment,
                    missing_secrets=missing_secrets,
                )
            else:
                raise RuntimeError(error_msg)

        logger.info(
            "webhook_secrets_validated",
            github_configured=settings.github.webhook_secret is not None,
            jira_configured=settings.jira.webhook_secret is not None,
        )

    yield

    # Shutdown
    logger.info("Shutting down JiraFlow Agent")

    # Close database connections
    try:
        from jiraflow.core.database import db

        await db.close()
        logger.info("database_connections_closed")
    except Exception as e:
        logger.error("database_shutdown_error", error=str(e))

    # Close Redis connections
    try:
        from jiraflow.core.cache import cache

        if cache._client is not None:
            # redis-py 5.x deprecates .close() in favor of .aclose() for asyncio clients
            aclose = getattr(cache._client, "aclose", None)
            if callable(aclose):
                await aclose()
            else:
                await cache._client.close()
        logger.info("redis_connection_closed")
    except Exception as e:
        logger.warning("redis_shutdown_warning", error=str(e))

    # Stop background workers
    try:
        from jiraflow.worker.queue import stop_workers

        await stop_workers()
        logger.info("background_workers_stopped")
    except Exception as e:
        logger.warning("background_workers_shutdown_warning", error=str(e))


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application
    """
    # Import OpenAPI configuration
    from jiraflow.api.openapi import get_openapi_config

    openapi_config = get_openapi_config()

    app = FastAPI(
        title=openapi_config["title"],
        version=openapi_config["version"],
        description=openapi_config["description"],
        docs_url="/api/docs",  # Always enable Swagger UI
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        openapi_tags=openapi_config.get("openapi_tags", []),
        contact=openapi_config.get("contact"),
        license_info=openapi_config.get("license_info"),
        servers=openapi_config.get("servers", []),
        lifespan=lifespan,
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # GZip compression middleware - reduces response sizes by 60-80%
    from fastapi.middleware.gzip import GZipMiddleware
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # Rate limiting middleware with fail-closed policy for auth endpoints
    from jiraflow.api.middleware.rate_limit import RateLimitMiddleware
    from jiraflow.api.middleware.usage_limits import UsageLimitMiddleware

    app.add_middleware(
        RateLimitMiddleware,
        fail_closed_paths=[
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/refresh",
            "/api/v1/auth/sso",
        ],
    )

    app.add_middleware(UsageLimitMiddleware)

    # Request ID middleware
    @app.middleware("http")
    async def add_request_id(request: Request, call_next: Callable) -> Response:
        """Attach a request id for correlation across proxies/services.

        - If the client/proxy already provided X-Request-ID, preserve it.
        - Otherwise, generate a new UUID.

        Also binds the request_id into structlog contextvars so *all* logs emitted
        while handling this request automatically carry request_id without having
        to thread it through every call.
        """
        import uuid

        incoming = request.headers.get("x-request-id")
        request_id = incoming.strip() if incoming else ""

        # Basic sanity: avoid logging/echoing absurdly large ids.
        if not request_id or len(request_id) > 128:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id

        # Best-effort: bind request id into structlog contextvars (if configured).
        # This makes correlation vastly easier in prod (esp. async worker logs).
        unbind = None
        try:
            from structlog.contextvars import bind_contextvars, unbind_contextvars

            bind_contextvars(request_id=request_id)
            unbind = unbind_contextvars
        except Exception:
            # If structlog contextvars isn't configured/available, proceed silently.
            pass

        try:
            response: Response = await call_next(request)
        finally:
            # Ensure we don't leak request-scoped context across requests.
            if callable(unbind):
                try:
                    unbind("request_id")
                except Exception:
                    pass

        response.headers.setdefault("X-Request-ID", request_id)
        return response

    # Logging middleware
    @app.middleware("http")
    async def log_requests(request: Request, call_next: Callable) -> Response:
        """Structured request logging.

        Logs both successful responses and exceptions with a duration + request_id.
        This makes production debugging far easier when a request blows up before a
        response object exists.
        """
        import time

        start_time = time.time()
        request_id = getattr(request.state, "request_id", None)

        try:
            response: Response = await call_next(request)
        except Exception as exc:
            process_time = (time.time() - start_time) * 1000
            logger.error(
                "request_failed",
                method=request.method,
                path=request.url.path,
                duration_ms=round(process_time, 2),
                request_id=request_id,
                error=str(exc),
                error_type=type(exc).__name__,
            )
            raise

        process_time = (time.time() - start_time) * 1000
        logger.info(
            "request_completed",
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_ms=round(process_time, 2),
            request_id=request_id,
        )

        return response

    # Exception handlers
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled_exception",
            error=str(exc),
            error_type=type(exc).__name__,
            path=request.url.path,
            request_id=getattr(request.state, "request_id", None),
        )

        if settings.debug:
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": "internal_server_error",
                    "message": str(exc),
                    "type": type(exc).__name__,
                },
            )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "message": "An unexpected error occurred",
            },
        )

        # Setup error handlers

    setup_error_handlers(app)

    # Register routers
    # Health endpoints are exposed both at the root (for k8s probes) and under /api/v1
    # (for clients that expect all API routes under a common prefix).
    app.include_router(health_router, tags=["Health"])
    app.include_router(health_router, prefix="/api/v1", tags=["Health"])

    app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])

    @app.get("/", include_in_schema=False)
    async def root():
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url="/api/docs")

    app.include_router(api_keys_router, prefix="/api/v1/auth", tags=["API Keys"])
    app.include_router(organizations_router, prefix="/api/v1/organizations", tags=["Organizations"])
    app.include_router(integrations_router, prefix="/api/v1/integrations", tags=["Integrations"])
    app.include_router(tickets_router, prefix="/api/v1/tickets", tags=["Tickets"])
    app.include_router(triage_router, prefix="/api/v1/triage", tags=["AI Triage"])
    app.include_router(billing_router, prefix="/api/v1/billing", tags=["Billing"])
    app.include_router(promotions_router, prefix="/api/v1/billing", tags=["Billing"])
    app.include_router(webhooks_router, prefix="/api/v1/webhooks", tags=["Webhooks"])
    app.include_router(dashboard_router, prefix="/api/v1/dashboard", tags=["Dashboard"])
    app.include_router(batch_router, prefix="/api/v1", tags=["Batch Operations"])
    app.include_router(reports_router, prefix="/api/v1", tags=["Reports"])
    app.include_router(workflows_router, prefix="/api/v1/workflows", tags=["Workflows"])
    logger.info("workflows_router_registered", path="/api/v1/workflows")

    app.include_router(memu_router, prefix="/api/v1", tags=["memU"])
    logger.info("memu_router_registered", path="/api/v1/memu")

    # Wire external Stripe routes (from backend/app/api)
    try:
        from backend.app.api.stripe_routes import router as stripe_router

        app.include_router(stripe_router, prefix="/api/stripe", tags=["billing"])
    except Exception:
        # Non-fatal: if backend stripe routes are unavailable in certain environments,
        # proceed without crashing application startup.
        logger.warning("stripe_routes_not_included")

    return app


# Create application instance
app = create_app()
