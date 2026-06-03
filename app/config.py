"""Application configuration management.

Loads settings from environment variables or .env file using pydantic-settings.
All configuration is centralized here — no hardcoded values in application code.
"""

import logging
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    DATABASE_URL: str = "sqlite:///./addressbook.db"

    # Logging
    LOG_LEVEL: str = "INFO"

    # API
    API_V1_PREFIX: str = "/api/v1"
    APP_NAME: str = "Address Book API"
    APP_VERSION: str = "1.0.0"


@lru_cache
def get_settings() -> Settings:
    """Create cached settings instance.

    Using lru_cache ensures settings are only loaded once
    from environment/file, then reused across the application.
    """
    settings = Settings()
    logger.info("Settings loaded successfully")
    return settings
