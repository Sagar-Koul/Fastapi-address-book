"""Tests for address CRUD operations.

Covers creation, retrieval, listing, update (full and partial),
deletion, and validation error handling.
"""

import pytest
from fastapi.testclient import TestClient

from tests.conftest import SAMPLE_ADDRESS, SAMPLE_ADDRESS_2


class TestCreateAddress:
    """Tests for POST /api/v1/addresses/"""

    def test_create_address_with_all_fields(self, client: TestClient) -> None:
        """Creating an address with all fields returns 201 with correct data."""
        response = client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS)

        assert response.status_code == 201
        data = response.json()
        assert data["street"] == SAMPLE_ADDRESS["street"]
        assert data["city"] == SAMPLE_ADDRESS["city"]
        assert data["state"] == SAMPLE_ADDRESS["state"]
        assert data["country"] == SAMPLE_ADDRESS["country"]
        assert data["postal_code"] == SAMPLE_ADDRESS["postal_code"]
        assert data["latitude"] == SAMPLE_ADDRESS["latitude"]
        assert data["longitude"] == SAMPLE_ADDRESS["longitude"]
        assert "id" in data
        assert "created_at" in data

    def test_create_address_minimal_fields(self, client: TestClient) -> None:
        """Creating an address with only required fields succeeds."""
        minimal = {
            "street": "10 Downing Street",
            "city": "London",
            "country": "UK",
            "latitude": 51.5034,
            "longitude": -0.1276,
        }
        response = client.post("/api/v1/addresses/", json=minimal)

        assert response.status_code == 201
        data = response.json()
        assert data["state"] is None
        assert data["postal_code"] is None

    def test_create_address_invalid_latitude(self, client: TestClient) -> None:
        """Latitude outside [-90, 90] returns 422."""
        invalid = {**SAMPLE_ADDRESS, "latitude": 91.0}
        response = client.post("/api/v1/addresses/", json=invalid)
        assert response.status_code == 422

    def test_create_address_invalid_longitude(self, client: TestClient) -> None:
        """Longitude outside [-180, 180] returns 422."""
        invalid = {**SAMPLE_ADDRESS, "longitude": -181.0}
        response = client.post("/api/v1/addresses/", json=invalid)
        assert response.status_code == 422

    def test_create_address_missing_required_field(self, client: TestClient) -> None:
        """Missing a required field returns 422."""
        incomplete = {"street": "123 Main St", "city": "Test"}
        response = client.post("/api/v1/addresses/", json=incomplete)
        assert response.status_code == 422

    def test_create_address_empty_street(self, client: TestClient) -> None:
        """Empty string for required field returns 422."""
        invalid = {**SAMPLE_ADDRESS, "street": ""}
        response = client.post("/api/v1/addresses/", json=invalid)
        assert response.status_code == 422


class TestGetAddress:
    """Tests for GET /api/v1/addresses/{address_id}"""

    def test_get_existing_address(self, client: TestClient, created_address: dict) -> None:
        """Retrieving an existing address returns 200 with correct data."""
        address_id = created_address["id"]
        response = client.get(f"/api/v1/addresses/{address_id}")

        assert response.status_code == 200
        assert response.json()["id"] == address_id
        assert response.json()["street"] == SAMPLE_ADDRESS["street"]

    def test_get_nonexistent_address(self, client: TestClient) -> None:
        """Retrieving a non-existent address returns 404."""
        response = client.get("/api/v1/addresses/9999")
        assert response.status_code == 404
        assert response.json()["error_code"] == "ADDRESS_NOT_FOUND"


class TestListAddresses:
    """Tests for GET /api/v1/addresses/"""

    def test_list_empty(self, client: TestClient) -> None:
        """Listing with no addresses returns empty list."""
        response = client.get("/api/v1/addresses/")

        assert response.status_code == 200
        data = response.json()
        assert data["addresses"] == []
        assert data["total"] == 0

    def test_list_with_addresses(self, client: TestClient) -> None:
        """Listing returns all created addresses."""
        client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS)
        client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS_2)

        response = client.get("/api/v1/addresses/")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["addresses"]) == 2

    def test_list_pagination(self, client: TestClient) -> None:
        """Pagination parameters work correctly."""
        client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS)
        client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS_2)

        response = client.get("/api/v1/addresses/?skip=0&limit=1")

        assert response.status_code == 200
        data = response.json()
        assert len(data["addresses"]) == 1
        assert data["total"] == 2
        assert data["skip"] == 0
        assert data["limit"] == 1

    def test_list_pagination_skip(self, client: TestClient) -> None:
        """Skip parameter offsets results correctly."""
        client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS)
        client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS_2)

        response = client.get("/api/v1/addresses/?skip=1&limit=10")

        assert response.status_code == 200
        data = response.json()
        assert len(data["addresses"]) == 1


class TestUpdateAddress:
    """Tests for PUT /api/v1/addresses/{address_id}"""

    def test_full_update(self, client: TestClient, created_address: dict) -> None:
        """Full update replaces all fields."""
        address_id = created_address["id"]
        response = client.put(
            f"/api/v1/addresses/{address_id}",
            json=SAMPLE_ADDRESS_2,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["street"] == SAMPLE_ADDRESS_2["street"]
        assert data["city"] == SAMPLE_ADDRESS_2["city"]

    def test_update_nonexistent(self, client: TestClient) -> None:
        """Updating a non-existent address returns 404."""
        response = client.put("/api/v1/addresses/9999", json=SAMPLE_ADDRESS)
        assert response.status_code == 404


class TestPatchAddress:
    """Tests for PATCH /api/v1/addresses/{address_id}"""

    def test_partial_update_single_field(self, client: TestClient, created_address: dict) -> None:
        """Updating a single field preserves other fields."""
        address_id = created_address["id"]
        response = client.patch(
            f"/api/v1/addresses/{address_id}",
            json={"city": "Brooklyn"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["city"] == "Brooklyn"
        assert data["street"] == SAMPLE_ADDRESS["street"]  # Unchanged

    def test_partial_update_coordinates(self, client: TestClient, created_address: dict) -> None:
        """Updating both coordinates together succeeds."""
        address_id = created_address["id"]
        response = client.patch(
            f"/api/v1/addresses/{address_id}",
            json={"latitude": 41.0, "longitude": -74.0},
        )

        assert response.status_code == 200
        assert response.json()["latitude"] == 41.0
        assert response.json()["longitude"] == -74.0

    def test_partial_update_single_coordinate_fails(self, client: TestClient, created_address: dict) -> None:
        """Updating only one coordinate returns 422."""
        address_id = created_address["id"]
        response = client.patch(
            f"/api/v1/addresses/{address_id}",
            json={"latitude": 41.0},
        )
        assert response.status_code == 422

    def test_patch_nonexistent(self, client: TestClient) -> None:
        """Patching a non-existent address returns 404."""
        response = client.patch("/api/v1/addresses/9999", json={"city": "Test"})
        assert response.status_code == 404


class TestDeleteAddress:
    """Tests for DELETE /api/v1/addresses/{address_id}"""

    def test_delete_existing(self, client: TestClient, created_address: dict) -> None:
        """Deleting an existing address returns 204."""
        address_id = created_address["id"]
        response = client.delete(f"/api/v1/addresses/{address_id}")
        assert response.status_code == 204

        # Verify it's actually gone
        get_response = client.get(f"/api/v1/addresses/{address_id}")
        assert get_response.status_code == 404

    def test_delete_nonexistent(self, client: TestClient) -> None:
        """Deleting a non-existent address returns 404."""
        response = client.delete("/api/v1/addresses/9999")
        assert response.status_code == 404
