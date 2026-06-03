"""Database connection and session management.

Configures SQLAlchemy engine and session factory for SQLite.
Provides a dependency-injectable session generator for FastAPI routes.
"""

import logging
from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


def create_db_engine() -> Engine:
    """Create and configure the SQLAlchemy engine."""
    settings = get_settings()

    engine = create_engine(
        settings.DATABASE_URL,
        # Required for SQLite to work with FastAPI's threaded request handling
        connect_args={"check_same_thread": False},
        # Log SQL in debug mode
        echo=settings.LOG_LEVEL == "DEBUG",
    )

    logger.info("Database engine created for: %s", settings.DATABASE_URL)
    return engine


# Enable WAL mode and foreign keys for SQLite
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Configure SQLite pragmas for better performance and data integrity."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session.

    Yields a SQLAlchemy session and ensures it is properly closed
    after the request completes, even if an error occurs.
    """
    db = SessionLocal()
    logger.debug("Database session opened")
    try:
        yield db
    except Exception:
        logger.error("Database session error — rolling back", exc_info=True)
        db.rollback()
        raise
    finally:
        db.close()
        logger.debug("Database session closed")


# Reusable type alias for dependency injection
SessionDep = Annotated[Session, Depends(get_db)]
