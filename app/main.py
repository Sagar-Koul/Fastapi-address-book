"""FastAPI application entry point.

Configures the application with:
- Lifespan handler for database initialization
- Logging configuration
- CORS middleware
- API versioning via router prefix
- Global exception handlers
"""

import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.exceptions import register_exception_handlers
from app.routers.addresses import router as addresses_router


def configure_logging() -> None:
    """Configure application-wide logging format and level."""
    settings = get_settings()
    logging.basicConfig(
        level=settings.LOG_LEVEL,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler.
    
    Startup: Creates database tables if they don't exist.
    Shutdown: Disposes of the database engine.
    """
    logger = logging.getLogger(__name__)
    
    # Startup
    logger.info("Starting %s v%s", get_settings().APP_NAME, get_settings().APP_VERSION)
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialized")
    
    yield
    
    # Shutdown
    engine.dispose()
    logger.info("Application shutdown complete")


def create_app() -> FastAPI:
    """Application factory — creates and configures the FastAPI instance."""
    configure_logging()
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "A RESTful API for managing an address book with geographic "
            "coordinate support and proximity-based search."
        ),
        lifespan=lifespan,
    )

    # CORS middleware (permissive for development)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers
    register_exception_handlers(app)

    # Include routers with API versioning prefix
    app.include_router(addresses_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
