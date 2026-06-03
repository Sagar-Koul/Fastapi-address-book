"""API route handlers for address operations.

Defines all address-related endpoints under the /addresses prefix.
Route handlers are intentionally thin — they validate input via Pydantic schemas,
delegate to the service layer, and return formatted responses.

All routes use `def` (not `async def`) since we use synchronous SQLAlchemy.
FastAPI automatically runs sync handlers in a thread pool.
"""

import logging
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.database import SessionDep
from app.schemas.address import (
    AddressCreate,
    AddressListResponse,
    AddressResponse,
    AddressUpdate,
    NearbySearchResponse,
)
from app.services import address_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/addresses", tags=["Addresses"])


@router.post(
    "/",
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new address",
    description="Create a new address entry with geographic coordinates.",
)
def create_address(
    address_data: AddressCreate,
    db: SessionDep,
) -> AddressResponse:
    """Create a new address in the address book."""
    logger.info("POST /addresses — Creating new address in '%s, %s'", address_data.city, address_data.country)
    address = address_service.create_address(db, address_data)
    return AddressResponse.model_validate(address)


@router.get(
    "/",
    response_model=AddressListResponse,
    summary="List all addresses",
    description="Retrieve a paginated list of all addresses in the address book.",
)
def list_addresses(
    db: SessionDep,
    skip: Annotated[int, Query(ge=0, description="Number of records to skip")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Maximum records to return")] = 20,
) -> AddressListResponse:
    """List all addresses with pagination support."""
    logger.info("GET /addresses — Listing addresses (skip=%d, limit=%d)", skip, limit)
    addresses, total = address_service.list_addresses(db, skip=skip, limit=limit)
    return AddressListResponse(
        addresses=[AddressResponse.model_validate(a) for a in addresses],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/nearby",
    response_model=list[NearbySearchResponse],
    summary="Find nearby addresses",
    description=(
        "Find all addresses within a given distance (in kilometers) "
        "from a reference point specified by latitude and longitude."
    ),
)
def find_nearby_addresses(
    db: SessionDep,
    latitude: Annotated[float, Query(ge=-90, le=90, description="Reference latitude")],
    longitude: Annotated[float, Query(ge=-180, le=180, description="Reference longitude")],
    distance_km: Annotated[float, Query(gt=0, description="Search radius in kilometers")],
) -> list[NearbySearchResponse]:
    """Find addresses within a specified distance from a reference point."""
    logger.info(
        "GET /addresses/nearby — Searching within %.2f km of (%.6f, %.6f)",
        distance_km,
        latitude,
        longitude,
    )
    results = address_service.find_nearby_addresses(
        db,
        latitude=latitude,
        longitude=longitude,
        distance_km=distance_km,
    )
    return [
        NearbySearchResponse(
            address=AddressResponse.model_validate(r.address),
            distance_km=r.distance_km,
        )
        for r in results
    ]


@router.get(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Get an address by ID",
    description="Retrieve a single address by its unique identifier.",
)
def get_address(
    address_id: int,
    db: SessionDep,
) -> AddressResponse:
    """Retrieve a specific address by its ID."""
    logger.info("GET /addresses/%d — Retrieving address", address_id)
    address = address_service.get_address(db, address_id)
    return AddressResponse.model_validate(address)


@router.put(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Fully update an address",
    description="Replace all fields of an existing address. All required fields must be provided.",
)
def update_address(
    address_id: int,
    address_data: AddressCreate,
    db: SessionDep,
) -> AddressResponse:
    """Fully update an existing address (all fields replaced)."""
    logger.info("PUT /addresses/%d — Full update", address_id)
    address = address_service.update_address(db, address_id, address_data)
    return AddressResponse.model_validate(address)


@router.patch(
    "/{address_id}",
    response_model=AddressResponse,
    summary="Partially update an address",
    description="Update specific fields of an existing address. Only provided fields will be changed.",
)
def patch_address(
    address_id: int,
    address_data: AddressUpdate,
    db: SessionDep,
) -> AddressResponse:
    """Partially update an existing address (only provided fields)."""
    logger.info("PATCH /addresses/%d — Partial update", address_id)
    address = address_service.patch_address(db, address_id, address_data)
    return AddressResponse.model_validate(address)


@router.delete(
    "/{address_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an address",
    description="Permanently delete an address from the address book.",
)
def delete_address(
    address_id: int,
    db: SessionDep,
) -> None:
    """Delete an address by its ID."""
    logger.info("DELETE /addresses/%d — Deleting address", address_id)
    address_service.delete_address(db, address_id)
