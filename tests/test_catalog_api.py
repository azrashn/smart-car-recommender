"""Tests for GET /api/vehicles and GET /api/vehicles/{id} (T05)."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.catalog.router import get_catalog_db
from app.config import DATA_DIR
from app.db.seed import seed_from_csv
from app.db.session import create_engine_from_url, get_session_factory
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Generator[TestClient, None, None]:
    db_url = f"sqlite:///{(tmp_path / 'catalog_test.db').as_posix()}"
    seed_from_csv(csv_path=DATA_DIR / "vehicles.csv", database_url=db_url)
    engine = create_engine_from_url(db_url)
    session_factory = get_session_factory(engine)

    def _override_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_catalog_db] = _override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_list_vehicles_returns_all_seeded_items(client: TestClient) -> None:
    response = client.get("/api/vehicles")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 10
    assert len(body["items"]) == body["total"]
    ids = [item["id"] for item in body["items"]]
    assert ids == sorted(ids)


def test_filter_by_brand_fuel_body_transmission_and_price(client: TestClient) -> None:
    response = client.get(
        "/api/vehicles",
        params={
            "brand": "toyota",
            "fuel_type": "hybrid",
            "body_type": "sedan",
            "transmission": "automatic",
            "min_price": 2_000_000,
            "max_price": 3_500_000,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    for item in body["items"]:
        assert item["brand"].lower() == "toyota"
        assert item["fuel_type"] == "hybrid"
        assert item["body_type"] == "sedan"
        assert item["transmission"] == "automatic"
        assert 2_000_000 <= item["price_try"] <= 3_500_000


def test_pagination_limit_and_offset(client: TestClient) -> None:
    all_items = client.get("/api/vehicles").json()["items"]
    page = client.get("/api/vehicles", params={"limit": 2, "offset": 1}).json()
    assert page["total"] == len(all_items)
    assert [item["id"] for item in page["items"]] == [
        all_items[1]["id"],
        all_items[2]["id"],
    ]


def test_invalid_price_range_returns_422(client: TestClient) -> None:
    response = client.get(
        "/api/vehicles",
        params={"min_price": 3_000_000, "max_price": 1_000_000},
    )
    assert response.status_code == 422


def test_invalid_enum_filter_returns_422(client: TestClient) -> None:
    response = client.get("/api/vehicles", params={"fuel_type": "lpg"})
    assert response.status_code == 422


def test_get_vehicle_by_id_success_and_404(client: TestClient) -> None:
    ok_resp = client.get("/api/vehicles/2")
    assert ok_resp.status_code == 200
    vehicle = ok_resp.json()
    assert vehicle["id"] == 2
    assert vehicle["spec_source_url"].startswith("http")

    missing_resp = client.get("/api/vehicles/99999")
    assert missing_resp.status_code == 404
    assert missing_resp.json() == {"detail": "Vehicle with id=99999 not found."}


def test_openapi_docs_include_catalog_routes(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()
    assert "/api/vehicles" in schema["paths"]
    assert "/api/vehicles/{vehicle_id}" in schema["paths"]
