"""Tests for proximity search functionality.

Verifies that the nearby endpoint correctly finds addresses
within a specified radius using geodesic distance calculation.
"""

from fastapi.testclient import TestClient

from tests.conftest import (
    SAMPLE_ADDRESS,
    SAMPLE_ADDRESS_2,
    SAMPLE_ADDRESS_LONDON,
    SAMPLE_ADDRESS_MINIMAL,
)


class TestProximitySearch:
    """Tests for GET /api/v1/addresses/nearby"""

    def _seed_addresses(self, client: TestClient) -> None:
        """Create a set of test addresses across different locations."""
        for addr in [SAMPLE_ADDRESS, SAMPLE_ADDRESS_2, SAMPLE_ADDRESS_LONDON, SAMPLE_ADDRESS_MINIMAL]:
            response = client.post("/api/v1/addresses/", json=addr)
            assert response.status_code == 201

    def test_find_nearby_addresses(self, client: TestClient) -> None:
        """Finds addresses within the specified radius."""
        self._seed_addresses(client)

        # Search near Empire State Building (NY) with 10km radius
        # Should find SAMPLE_ADDRESS (350 Fifth Ave) which is very close
        response = client.get(
            "/api/v1/addresses/nearby",
            params={
                "latitude": 40.748817,
                "longitude": -73.985428,
                "distance_km": 10,
            },
        )

        assert response.status_code == 200
        results = response.json()
        assert len(results) >= 1

        # Results should be sorted by distance
        distances = [r["distance_km"] for r in results]
        assert distances == sorted(distances)

    def test_find_no_nearby_addresses(self, client: TestClient) -> None:
        """Returns empty list when no addresses are within radius."""
        self._seed_addresses(client)

        # Search in the middle of the Pacific Ocean
        response = client.get(
            "/api/v1/addresses/nearby",
            params={
                "latitude": 0.0,
                "longitude": -160.0,
                "distance_km": 1,
            },
        )

        assert response.status_code == 200
        assert response.json() == []

    def test_find_nearby_london_addresses(self, client: TestClient) -> None:
        """Finds London addresses when searching near London."""
        self._seed_addresses(client)

        # Search near London with a small radius
        response = client.get(
            "/api/v1/addresses/nearby",
            params={
                "latitude": 51.51,
                "longitude": -0.14,
                "distance_km": 5,
            },
        )

        assert response.status_code == 200
        results = response.json()
        # Should find both London addresses but not the US ones
        cities = [r["address"]["city"] for r in results]
        assert all(city == "London" for city in cities)
        assert len(results) == 2

    def test_large_radius_finds_all(self, client: TestClient) -> None:
        """A very large radius should find all addresses."""
        self._seed_addresses(client)

        response = client.get(
            "/api/v1/addresses/nearby",
            params={
                "latitude": 45.0,
                "longitude": -50.0,
                "distance_km": 20000,  # Half the Earth's circumference
            },
        )

        assert response.status_code == 200
        assert len(response.json()) == 4

    def test_includes_distance_in_response(self, client: TestClient) -> None:
        """Each result includes the computed distance."""
        self._seed_addresses(client)

        response = client.get(
            "/api/v1/addresses/nearby",
            params={
                "latitude": 40.748817,
                "longitude": -73.985428,
                "distance_km": 10,
            },
        )

        assert response.status_code == 200
        for result in response.json():
            assert "distance_km" in result
            assert isinstance(result["distance_km"], float)
            assert result["distance_km"] >= 0

    def test_invalid_latitude(self, client: TestClient) -> None:
        """Invalid latitude in query returns 422."""
        response = client.get(
            "/api/v1/addresses/nearby",
            params={"latitude": 91.0, "longitude": 0.0, "distance_km": 10},
        )
        assert response.status_code == 422

    def test_negative_distance(self, client: TestClient) -> None:
        """Negative distance returns 422."""
        response = client.get(
            "/api/v1/addresses/nearby",
            params={"latitude": 40.0, "longitude": -74.0, "distance_km": -5},
        )
        assert response.status_code == 422

    def test_zero_distance(self, client: TestClient) -> None:
        """Zero distance returns 422 (must be greater than zero)."""
        response = client.get(
            "/api/v1/addresses/nearby",
            params={"latitude": 40.0, "longitude": -74.0, "distance_km": 0},
        )
        assert response.status_code == 422

    def test_missing_parameters(self, client: TestClient) -> None:
        """Missing required query parameters returns 422."""
        response = client.get(
            "/api/v1/addresses/nearby",
            params={"latitude": 40.0},
        )
        assert response.status_code == 422
