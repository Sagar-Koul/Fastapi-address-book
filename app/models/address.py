"""SQLAlchemy ORM model for the Address entity.

Defines the database schema for storing addresses with geographic coordinates.
Uses SQLAlchemy 2.0 Mapped[] annotation style for full type hint support.
"""

from datetime import datetime

from sqlalchemy import Float, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Address(Base):
    """Represents a physical address with geographic coordinates.
    
    Attributes:
        id: Unique identifier, auto-incremented.
        street: Street address line.
        city: City name.
        state: State/province/region (optional — not all countries use states).
        country: Country name or ISO code.
        postal_code: ZIP/postal code (optional — not universally required).
        latitude: Geographic latitude coordinate (-90 to 90).
        longitude: Geographic longitude coordinate (-180 to 180).
        created_at: Timestamp of record creation.
        updated_at: Timestamp of last update.
    """

    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    street: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        onupdate=func.now(),
        nullable=True,
    )

    def __repr__(self) -> str:
        return (
            f"<Address(id={self.id}, street='{self.street}', "
            f"city='{self.city}', country='{self.country}', "
            f"lat={self.latitude}, lon={self.longitude})>"
        )
