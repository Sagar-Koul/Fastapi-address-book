# Address Book API

A production-quality address book application built with FastAPI and Python 3.10+, featuring complete CRUD operations and geographic proximity search.

This project was built following industry best practices for FastAPI:
- Layered architecture (Routers → Services → Models)
- Type safety with Pydantic v2 and SQLAlchemy 2.0 (Sync/Mapped)
- Geographic distance calculations via `geopy` (Vincenty/Karney formula)
- Comprehensive test suite with pytest
- Environment-based configuration with `pydantic-settings`
- Docker support

## Requirements

- Python 3.10+
- (Optional) Docker and Docker Compose

## Quick Start (Local Setup)

The application can be running locally in under 2 minutes:

1. **Clone the repository and enter the directory:**
   ```bash
   git clone <repository_url>
   cd address-book
   ```

2. **Create and activate a virtual environment:**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate
   
   # Linux/macOS
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   
   # Or for running tests:
   pip install -r requirements-dev.txt
   ```

4. **Set up configuration:**
   ```bash
   # Create a copy of the example config
   # Windows
   copy .env.example .env
   
   # Linux/macOS
   cp .env.example .env
   ```

5. **Start the application:**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **View Swagger Documentation:**
   Open your browser and navigate to: http://127.0.0.1:8000/docs

## Quick Start (Docker)

If you prefer using Docker:

```bash
# Build and start the container
docker-compose up --build -d

# View logs
docker-compose logs -f

# The API will be available at http://localhost:8000
```

## Running Tests

Ensure you have installed the development dependencies (`requirements-dev.txt`):

```bash
# Run all tests
pytest

# Run tests with verbosity
pytest -v
```

## API Features

All endpoints are prefixed with `/api/v1/addresses`.

### Core CRUD
- `POST /` - Create a new address (Requires: street, city, country, lat, lon)
- `GET /` - List all addresses (Supports pagination via `skip` and `limit`)
- `GET /{id}` - Retrieve a specific address
- `PUT /{id}` - Fully update an address
- `PATCH /{id}` - Partially update an address (e.g. only update the city)
- `DELETE /{id}` - Delete an address

### Geographic Search
- `GET /nearby` - Find addresses within a given distance from a coordinate.
  - Parameters: `latitude`, `longitude`, `distance_km`
  - Uses highly accurate geodesic calculations to sort addresses by proximity.

## Technical Decisions & Tradeoffs

- **SQLite + Sync SQLAlchemy**: Used SQLite to fulfill the assignment requirement simply. For SQLite, sync SQLAlchemy performs just as well as (and is simpler than) async.
- **geopy**: Used for geodesic distance calculations instead of a hand-rolled Haversine function. It's more accurate and less error-prone.
- **In-Memory Filtering**: Proximity search is done in Python rather than at the database level because SQLite does not natively support geospatial queries (without the SpatiaLite extension, which complicates installation). For production with PostgreSQL, PostGIS would be preferred.
