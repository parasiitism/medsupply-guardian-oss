# Creates and assembles the application


from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from medsupply_guardian.api.health import router as health_router
from medsupply_guardian.api.v1.router import api_v1_router
from medsupply_guardian.core.config import Settings, get_settings
from medsupply_guardian.core.logging import configure_logging
from medsupply_guardian.middleware.request_id import RequestIDMiddleware
from medsupply_guardian.core.exceptions import (
    InventoryNotFoundError,
    inventory_not_found_handler,
)
from medsupply_guardian.core.database import create_source_engine

def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    application_settings = settings or get_settings()

    configure_logging(
        log_level=application_settings.log_level,
        service_name=application_settings.service_name,
        environment=application_settings.environment,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.source_engine = None

        if application_settings.source_database_url is not None:
            app.state.source_engine=create_source_engine(application_settings)
        
        app.state.is_ready = True
        
        try:
            yield
        finally:
            app.state.is_ready = False

            if app.state.source_engine is not None:
                app.state.source_engine.dispose()
                app.state.source_engine=None

    application = FastAPI(
        title=application_settings.app_name,
        version=application_settings.app_version,
        debug=application_settings.debug,
        lifespan=lifespan,
        docs_url="/docs" if application_settings.environment != "production" else None,
        redoc_url="/redoc" if application_settings.environment != "production" else None,
        openapi_url=("/openapi.json" if application_settings.environment != "production" else None),
    )
    application.add_exception_handler(
        InventoryNotFoundError,
        inventory_not_found_handler,
    )
    application.add_middleware(RequestIDMiddleware)

    def get_application_settings() -> Settings:
        return application_settings

    application.dependency_overrides[get_settings] = get_application_settings
    application.include_router(health_router)
    application.include_router(
        api_v1_router,
        prefix=application_settings.api_v1_prefix,
    )
    return application


app = create_app()
