"""Business logic layer for address operations.

Contains all address-related business logic, separated from HTTP concerns.
The service layer operates on ORM models and raises application exceptions,
keeping route handlers thin and focused on HTTP request/response handling.
"""

import logging
from dataclasses import dataclass

from geopy.distance import geodesic
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import AddressNotFoundError
from app.models.address import Address
from app.schemas.address import AddressCreate, AddressUpdate

logger = logging.getLogger(__name__)


@dataclass
class NearbyResult:
    """Holds an address along with its computed distance from the query point."""
    address: Address
    distance_km: float


def create_address(db: Session, address_data: AddressCreate) -> Address:
    """Create a new address record in the database.
    
    Args:
        db: Database session.
        address_data: Validated address data from the request.
    
    Returns:
        The newly created Address object with generated id and timestamps.
    """
    address = Address(**address_data.model_dump())
    db.add(address)
    db.commit()
    db.refresh(address)

    logger.info(
        "Created address id=%d: '%s, %s, %s' at (%.6f, %.6f)",
        address.id,
        address.street,
        address.city,
        address.country,
        address.latitude,
        address.longitude,
    )
    return address


def get_address(db: Session, address_id: int) -> Address:
    """Retrieve a single address by its ID.
    
    Args:
        db: Database session.
        address_id: The ID of the address to retrieve.
    
    Returns:
        The Address object.
    
    Raises:
        AddressNotFoundError: If no address exists with the given ID.
    """
    address = db.get(Address, address_id)
    if address is None:
        logger.warning("Address not found: id=%d", address_id)
        raise AddressNotFoundError(address_id)

    logger.debug("Retrieved address id=%d", address_id)
    return address


def list_addresses(
    db: Session, skip: int = 0, limit: int = 20
) -> tuple[list[Address], int]:
    """Retrieve a paginated list of all addresses.
    
    Args:
        db: Database session.
        skip: Number of records to skip (for pagination).
        limit: Maximum number of records to return.
    
    Returns:
        Tuple of (list of addresses, total count).
    """
    total = db.scalar(select(func.count(Address.id)))
    addresses = (
        db.scalars(
            select(Address)
            .offset(skip)
            .limit(limit)
            .order_by(Address.id)
        )
        .all()
    )

    logger.info(
        "Listed addresses: returning %d of %d total (skip=%d, limit=%d)",
        len(addresses),
        total,
        skip,
        limit,
    )
    return list(addresses), total or 0


def update_address(
    db: Session, address_id: int, address_data: AddressCreate
) -> Address:
    """Fully update an existing address (all fields replaced).
    
    Args:
        db: Database session.
        address_id: The ID of the address to update.
        address_data: Complete address data for the update.
    
    Returns:
        The updated Address object.
    
    Raises:
        AddressNotFoundError: If no address exists with the given ID.
    """
    address = get_address(db, address_id)

    for field, value in address_data.model_dump().items():
        setattr(address, field, value)

    db.commit()
    db.refresh(address)

    logger.info("Fully updated address id=%d", address_id)
    return address


def patch_address(
    db: Session, address_id: int, address_data: AddressUpdate
) -> Address:
    """Partially update an existing address (only provided fields).
    
    Args:
        db: Database session.
        address_id: The ID of the address to update.
        address_data: Partial address data — only non-None fields are applied.
    
    Returns:
        The updated Address object.
    
    Raises:
        AddressNotFoundError: If no address exists with the given ID.
    """
    address = get_address(db, address_id)
    update_fields = address_data.model_dump(exclude_unset=True)

    if not update_fields:
        logger.info("Patch request for address id=%d with no changes", address_id)
        return address

    for field, value in update_fields.items():
        setattr(address, field, value)

    db.commit()
    db.refresh(address)

    logger.info(
        "Partially updated address id=%d (fields: %s)",
        address_id,
        ", ".join(update_fields.keys()),
    )
    return address


def delete_address(db: Session, address_id: int) -> None:
    """Delete an address by its ID.
    
    Args:
        db: Database session.
        address_id: The ID of the address to delete.
    
    Raises:
        AddressNotFoundError: If no address exists with the given ID.
    """
    address = get_address(db, address_id)
    db.delete(address)
    db.commit()

    logger.info("Deleted address id=%d", address_id)


def find_nearby_addresses(
    db: Session,
    latitude: float,
    longitude: float,
    distance_km: float,
) -> list[NearbyResult]:
    """Find all addresses within a given distance from a reference point.
    
    Uses geopy's geodesic distance calculation (Karney's method on the
    WGS-84 ellipsoid) for accurate results. All addresses are fetched
    and filtered in-memory — suitable for SQLite where spatial indexes
    are not available.
    
    Args:
        db: Database session.
        latitude: Reference point latitude.
        longitude: Reference point longitude.
        distance_km: Maximum distance in kilometers.
    
    Returns:
        List of NearbyResult objects, sorted by distance (nearest first).
    """
    reference_point = (latitude, longitude)
    all_addresses = db.scalars(select(Address)).all()

    logger.debug(
        "Proximity search: ref=(%.6f, %.6f), radius=%.2f km, candidates=%d",
        latitude,
        longitude,
        distance_km,
        len(all_addresses),
    )

    results: list[NearbyResult] = []

    for address in all_addresses:
        address_point = (address.latitude, address.longitude)
        dist = geodesic(reference_point, address_point).km

        if dist <= distance_km:
            results.append(NearbyResult(address=address, distance_km=round(dist, 3)))

    # Sort by distance, nearest first
    results.sort(key=lambda r: r.distance_km)

    logger.info(
        "Proximity search found %d addresses within %.2f km of (%.6f, %.6f)",
        len(results),
        distance_km,
        latitude,
        longitude,
    )
    return results
