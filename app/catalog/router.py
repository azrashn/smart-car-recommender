"""FastAPI endpoints for the vehicle catalogue (T05)."""

from __future__ import annotations

from collections.abc import Generator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.catalog.service import get_vehicle_by_id, list_vehicles
from app.config import get_settings
from app.db.models import VehicleRecord
from app.db.seed import seed_from_csv
from app.db.session import get_engine, get_session_factory, init_db
from app.schemas.preference import BodyType, FuelType
from app.schemas.vehicle import Transmission, Vehicle, VehicleListResponse

router = APIRouter(prefix="/api/vehicles", tags=["catalog"])


def get_catalog_db() -> Generator[Session, None, None]:
    """Yield a DB session for catalogue endpoints, auto-seeding if DB is empty."""
    engine = get_engine()
    init_db(engine)
    session_factory = get_session_factory(engine)
    with session_factory() as check_session:
        count = int(check_session.scalar(select(func.count()).select_from(VehicleRecord)) or 0)
    if count == 0:
        settings = get_settings()
        seed_from_csv(csv_path=settings.vehicles_csv_path, engine=engine)

    db = session_factory()
    try:
        yield db
    finally:
        db.close()


DbSession = Annotated[Session, Depends(get_catalog_db)]


@router.get("", response_model=VehicleListResponse, summary="List and filter vehicles")
def get_vehicles(
    db: DbSession,
    brand: Annotated[
        str | None,
        Query(min_length=1, max_length=50, description="Filter by brand (case-insensitive)."),
    ] = None,
    fuel_type: Annotated[
        FuelType | None,
        Query(description="Filter by fuel type (petrol, diesel, hybrid, electric)."),
    ] = None,
    body_type: Annotated[
        BodyType | None,
        Query(description="Filter by body type (hatchback, sedan, suv, wagon, mpv)."),
    ] = None,
    transmission: Annotated[
        Transmission | None,
        Query(description="Filter by transmission (manual, automatic)."),
    ] = None,
    min_price: Annotated[
        int | None,
        Query(ge=0, description="Minimum price in TRY."),
    ] = None,
    max_price: Annotated[
        int | None,
        Query(gt=0, description="Maximum price in TRY."),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=100, description="Maximum number of items to return."),
    ] = 20,
    offset: Annotated[
        int,
        Query(ge=0, description="Pagination offset."),
    ] = 0,
) -> VehicleListResponse:
    """Return filtered vehicles from the SQLite catalogue."""
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=422,
            detail=f"min_price ({min_price}) must be <= max_price ({max_price})",
        )

    return list_vehicles(
        db,
        brand=brand,
        fuel_type=fuel_type.value if fuel_type is not None else None,
        body_type=body_type.value if body_type is not None else None,
        transmission=transmission,
        min_price=min_price,
        max_price=max_price,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{vehicle_id}",
    response_model=Vehicle,
    responses={404: {"description": "Vehicle not found"}},
    summary="Get vehicle details by ID",
)
def get_vehicle(
    db: DbSession,
    vehicle_id: Annotated[int, Path(ge=1, description="Vehicle ID from the catalogue.")],
) -> Vehicle:
    """Return a single vehicle by ID, or 404 if it does not exist."""
    vehicle = get_vehicle_by_id(db, vehicle_id)
    if vehicle is None:
        raise HTTPException(
            status_code=404,
            detail=f"Vehicle with id={vehicle_id} not found.",
        )
    return vehicle
