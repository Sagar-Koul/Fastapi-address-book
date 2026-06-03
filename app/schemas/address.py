"""Pydantic schemas for address validation and serialization.

Defines request/response models with field-level validation.
All input validation happens here at the API boundary — invalid data
never reaches the service or database layer.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator


# --- Reusable Annotated Types ---

Latitude = Annotated[
    float,
    Field(
        ge=-90,
        le=90,
        description="Latitude coordinate (-90 to 90)",
        examples=[40.7128],
    ),
]

Longitude = Annotated[
    float,
    Field(
        ge=-180,
        le=180,
        description="Longitude coordinate (-180 to 180)",
        examples=[-74.0060],
    ),
]


# --- Request Schemas ---


class AddressCreate(BaseModel):
    """Schema for creating a new address.
    
    Required fields: street, city, country, latitude, longitude.
    Optional fields: state, postal_code (not all addresses have these).
    """

    street: str = Field(
        min_length=1,
        max_length=255,
        description="Street address",
        examples=["123 Main Street"],
    )
    city: str = Field(
        min_length=1,
        max_length=100,
        description="City name",
        examples=["New York"],
    )
    state: str | None = Field(
        default=None,
        max_length=100,
        description="State, province, or region (optional)",
        examples=["NY"],
    )
    country: str = Field(
        min_length=1,
        max_length=100,
        description="Country name or ISO code",
        examples=["US"],
    )
    postal_code: str | None = Field(
        default=None,
        max_length=20,
        description="ZIP or postal code (optional)",
        examples=["10001"],
    )
    latitude: Latitude
    longitude: Longitude


class AddressUpdate(BaseModel):
    """Schema for partially updating an address.
    
    All fields are optional — only provided fields will be updated.
    Coordinates must be provided together if either is specified.
    """

    street: str | None = Field(default=None, min_length=1, max_length=255)
    city: str | None = Field(default=None, min_length=1, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    country: str | None = Field(default=None, min_length=1, max_length=100)
    postal_code: str | None = Field(default=None, max_length=20)
    latitude: Latitude | None = None
    longitude: Longitude | None = None

    @model_validator(mode="after")
    def validate_coordinate_pair(self) -> "AddressUpdate":
        """Ensure coordinates are updated together to maintain data consistency."""
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                "Both latitude and longitude must be provided together"
            )
        return self


# --- Response Schemas ---


class AddressResponse(BaseModel):
    """Schema for address responses.
    
    Includes all address fields plus auto-generated metadata.
    Uses from_attributes mode for seamless ORM model conversion.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    street: str
    city: str
    state: str | None = None
    country: str
    postal_code: str | None = None
    latitude: float
    longitude: float
    created_at: datetime
    updated_at: datetime | None = None


class AddressListResponse(BaseModel):
    """Paginated list of addresses."""

    addresses: list[AddressResponse]
    total: int
    skip: int
    limit: int


class NearbySearchResponse(BaseModel):
    """Response for proximity search, includes distance from query point."""

    address: AddressResponse
    distance_km: float = Field(description="Distance from query point in kilometers")
