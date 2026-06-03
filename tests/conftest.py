"""Shared test fixtures for the address book test suite.

Configures an in-memory SQLite database for test isolation.
Each test function gets a fresh database and HTTP client.
"""

import pytest
from collections.abc import Generator
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_db
from app.main import app

# In-memory SQLite for test isolation
TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,  # Reuse same connection for in-memory DB
)
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(autouse=True)
def setup_database() -> Generator[None, None, None]:
    """Create all tables before each test, drop them after."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Provide a clean database session for each test."""
    session = TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Provide a test HTTP client with the test database injected."""
    def override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass  # Session cleanup handled by db_session fixture

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# --- Sample Data Fixtures ---

SAMPLE_ADDRESS = {
    "street": "350 Fifth Avenue",
    "city": "New York",
    "state": "NY",
    "country": "US",
    "postal_code": "10118",
    "latitude": 40.748817,
    "longitude": -73.985428,
}

SAMPLE_ADDRESS_2 = {
    "street": "1600 Amphitheatre Parkway",
    "city": "Mountain View",
    "state": "CA",
    "country": "US",
    "postal_code": "94043",
    "latitude": 37.422,
    "longitude": -122.084,
}

SAMPLE_ADDRESS_LONDON = {
    "street": "Baker Street 221B",
    "city": "London",
    "country": "UK",
    "latitude": 51.5237,
    "longitude": -0.1585,
}

SAMPLE_ADDRESS_MINIMAL = {
    "street": "10 Downing Street",
    "city": "London",
    "country": "UK",
    "latitude": 51.5034,
    "longitude": -0.1276,
}


@pytest.fixture
def sample_address() -> dict:
    """Return a copy of sample address data."""
    return SAMPLE_ADDRESS.copy()


@pytest.fixture
def created_address(client: TestClient) -> dict:
    """Create and return a sample address via the API."""
    response = client.post("/api/v1/addresses/", json=SAMPLE_ADDRESS)
    assert response.status_code == 201
    return response.json()
