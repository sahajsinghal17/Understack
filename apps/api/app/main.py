from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import router
from app.core.config import Settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.infrastructure import Infrastructure, resolve_connection_urls
from app.core.middleware import register_request_middleware


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    show_docs = settings.environment != "production"
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        infrastructure = Infrastructure(resolve_connection_urls(settings))
        application.state.infrastructure = infrastructure
        try:
            yield
        finally:
            infrastructure.close()

    app = FastAPI(
        lifespan=lifespan,
        title="Understack API",
        version="0.1.0",
        # Keep observability local and explicit. Imported code and request details
        # must not be captured by framework-managed telemetry/exporters.
        telemetry={
            "tracing": False,
            "metrics": False,
            "logs": False,
            "operation_spans": False,
            "auto_configure": False,
        },
        docs_url="/docs" if show_docs else None,
        redoc_url="/redoc" if show_docs else None,
        openapi_url="/openapi.json" if show_docs else None,
    )
    app.state.settings = settings
    register_error_handlers(app)
    register_request_middleware(app, configure_logging(settings.log_level))
    # CORS wraps request handling so even handled errors have the appropriate CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID"],
    )
    app.include_router(router)
    return app


app = create_app()
