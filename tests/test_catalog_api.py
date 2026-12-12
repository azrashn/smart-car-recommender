"""Tests for GET /api/vehicles and GET /api/vehicles/{id} (T05)."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.catalog.router import get_catalog_db
from app.config import DATA_DIR, get_settings
from app.db.seed import seed_from_csv
from app.db.session import create_engine_from_url, get_engine, get_session_factory
from app.engine.service import load_catalog_vehicles
from app.main import create_app
from app.schemas.vehicle import Vehicle

MAX_LIMIT = 100  # API maximum page size; larger catalogues are read page by page.


@pytest.fixture
def isolated_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Generator[Path, None, None]:
    """Point DATABASE_URL and VEHICLES_CSV_PATH at tmp_path so startup never touches automatch.db."""
    csv_path = tmp_path / "vehicles.csv"
    csv_path.write_text((DATA_DIR / "vehicles.csv").read_text(encoding="utf-8"), encoding="utf-8")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{(tmp_path / 'catalog_test.db').as_posix()}")
    monkeypatch.setenv("VEHICLES_CSV_PATH", str(csv_path))
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield csv_path
    get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def client(isolated_settings: Path, tmp_path: Path) -> Generator[TestClient, None, None]:
    db_url = f"sqlite:///{(tmp_path / 'catalog_test.db').as_posix()}"
    seed_from_csv(csv_path=isolated_settings, database_url=db_url)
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


def _fetch_all_items(client: TestClient, **filters: object) -> list[dict]:
    items: list[dict] = []
    offset = 0
    while True:
        page = client.get(
            "/api/vehicles", params={**filters, "limit": MAX_LIMIT, "offset": offset}
        ).json()
        items.extend(page["items"])
        offset += MAX_LIMIT
        if offset >= page["total"]:
            return items


def test_list_vehicles_returns_all_seeded_items(
    client: TestClient, isolated_settings: Path
) -> None:
    # Count comes from the CSV itself, so data PRs that add vehicles never break this test.
    expected_ids = sorted(v.id for v in load_catalog_vehicles(isolated_settings))

    response = client.get("/api/vehicles", params={"limit": MAX_LIMIT})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(expected_ids)
    assert [item["id"] for item in _fetch_all_items(client)] == expected_ids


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
    all_items = _fetch_all_items(client)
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


# --- Startup sync (CSV changes reach /api/vehicles) ------------------------------


def _csv_without_last_row(csv_path: Path) -> tuple[str, str]:
    full = csv_path.read_text(encoding="utf-8")
    lines = full.rstrip("\n").split("\n")
    return full, "\n".join(lines[:-1]) + "\n"


def test_startup_reloads_catalogue_when_csv_changes(isolated_settings: Path) -> None:
    full_csv, shorter_csv = _csv_without_last_row(isolated_settings)
    expected_total = full_csv.rstrip("\n").count("\n")  # data rows, header excluded

    # An existing database built from an older CSV with one vehicle less.
    isolated_settings.write_text(shorter_csv, encoding="utf-8")
    seed_from_csv(csv_path=isolated_settings, engine=get_engine())
    isolated_settings.write_text(full_csv, encoding="utf-8")

    with TestClient(create_app()) as client:
        body = client.get("/api/vehicles", params={"limit": 100}).json()

    assert body["total"] == expected_total


def test_startup_keeps_catalogue_when_csv_is_invalid(isolated_settings: Path) -> None:
    full_csv, _ = _csv_without_last_row(isolated_settings)
    seed_from_csv(csv_path=isolated_settings, engine=get_engine())
    seeded_total = full_csv.rstrip("\n").count("\n")

    isolated_settings.write_text(full_csv.replace("id,", "vehicle_id,", 1), encoding="utf-8")

    with TestClient(create_app()) as client:
        response = client.get("/api/vehicles", params={"limit": 100})

    assert response.status_code == 200
    assert response.json()["total"] == seeded_total


# --- T07: filter combinations, paging and contract ------------------------------
# Expected results are computed from the CSV with plain Python, so the tests stay
# valid when data PRs add vehicles.

FILTER_CASES = [
    pytest.param({"brand": "TOYOTA"}, id="brand-case-insensitive"),
    pytest.param({"fuel_type": "electric"}, id="fuel"),
    pytest.param({"body_type": "suv"}, id="body"),
    pytest.param({"transmission": "manual"}, id="transmission"),
    pytest.param({"min_price": 2_500_000}, id="min-price"),
    pytest.param({"max_price": 2_000_000}, id="max-price"),
    pytest.param({"fuel_type": "hybrid", "body_type": "suv"}, id="fuel+body"),
    pytest.param(
        {"brand": "peugeot", "fuel_type": "hybrid", "body_type": "suv"}, id="brand+fuel+body"
    ),
    pytest.param(
        {"fuel_type": "electric", "transmission": "automatic", "max_price": 2_500_000},
        id="fuel+transmission+max",
    ),
    pytest.param(
        {"transmission": "automatic", "min_price": 1_500_000, "max_price": 2_500_000},
        id="transmission+price-range",
    ),
    pytest.param({"body_type": "sedan", "min_price": 3_000_000}, id="body+min"),
    pytest.param({"brand": "NoSuchBrand"}, id="no-match"),
]


def _matches(vehicle: Vehicle, params: dict[str, object]) -> bool:
    brand = params.get("brand")
    min_price = params.get("min_price")
    max_price = params.get("max_price")
    return (
        (brand is None or vehicle.brand.lower() == str(brand).lower())
        and all(
            getattr(vehicle, field) == params[field]
            for field in ("fuel_type", "body_type", "transmission")
            if field in params
        )
        and (min_price is None or vehicle.price_try >= min_price)
        and (max_price is None or vehicle.price_try <= max_price)
    )


@pytest.mark.parametrize("params", FILTER_CASES)
def test_filters_return_exactly_the_matching_vehicles(
    client: TestClient, isolated_settings: Path, params: dict[str, object]
) -> None:
    expected_ids = sorted(
        v.id for v in load_catalog_vehicles(isolated_settings) if _matches(v, params)
    )

    response = client.get("/api/vehicles", params={**params, "limit": MAX_LIMIT})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(expected_ids)
    assert [item["id"] for item in _fetch_all_items(client, **params)] == expected_ids


@pytest.mark.parametrize(
    "params",
    [{"fuel_type": "electric"}, {"body_type": "suv"}, {"transmission": "manual"}],
)
def test_single_filters_are_not_vacuous(client: TestClient, params: dict[str, str]) -> None:
    items = client.get("/api/vehicles", params={**params, "limit": MAX_LIMIT}).json()["items"]

    assert items, f"catalogue has no vehicle for {params}; the filter test above proves nothing"


def test_exact_price_bounds_are_inclusive(client: TestClient, isolated_settings: Path) -> None:
    vehicle = load_catalog_vehicles(isolated_settings)[0]

    body = client.get(
        "/api/vehicles",
        params={"min_price": vehicle.price_try, "max_price": vehicle.price_try},
    ).json()

    assert vehicle.id in [item["id"] for item in body["items"]]


def test_paging_through_all_pages_returns_every_vehicle_once(client: TestClient) -> None:
    total = client.get("/api/vehicles", params={"limit": 1}).json()["total"]
    seen: list[int] = []
    for offset in range(0, total, 7):
        page = client.get("/api/vehicles", params={"limit": 7, "offset": offset}).json()
        assert page["total"] == total
        seen.extend(item["id"] for item in page["items"])

    assert seen == sorted(set(seen))
    assert len(seen) == total


def test_offset_past_the_end_returns_empty_page(client: TestClient) -> None:
    total = client.get("/api/vehicles", params={"limit": 1}).json()["total"]

    body = client.get("/api/vehicles", params={"offset": total + 5}).json()

    assert body == {"total": total, "items": []}


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"min_price": -1}, {"max_price": 0}],
)
def test_out_of_range_paging_and_price_return_422(
    client: TestClient, params: dict[str, int]
) -> None:
    assert client.get("/api/vehicles", params=params).status_code == 422


def test_detail_matches_csv_row_for_every_vehicle(
    client: TestClient, isolated_settings: Path
) -> None:
    for vehicle in load_catalog_vehicles(isolated_settings):
        response = client.get(f"/api/vehicles/{vehicle.id}")

        assert response.status_code == 200
        assert response.json() == vehicle.model_dump(mode="json")


def test_list_items_carry_sources_and_price_check_date(client: TestClient) -> None:
    items = client.get("/api/vehicles", params={"limit": MAX_LIMIT}).json()["items"]

    for item in items:
        assert item["spec_source_url"].startswith(("http://", "https://"))
        assert item["price_source_url"].startswith(("http://", "https://"))
        assert item["price_checked_at"]
