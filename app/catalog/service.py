"""Catalogue query service for M1 (T05)."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import VehicleRecord
from app.schemas.vehicle import Vehicle, VehicleListResponse


def list_vehicles(
    db: Session,
    *,
    brand: str | None = None,
    fuel_type: str | None = None,
    body_type: str | None = None,
    transmission: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    limit: int = 20,
    offset: int = 0,
) -> VehicleListResponse:
    """Query filtered vehicles from SQLite and return total count + paginated items."""
    filters = []
    if brand is not None and brand.strip():
        filters.append(func.lower(VehicleRecord.brand) == brand.strip().lower())
    if fuel_type is not None:
        filters.append(VehicleRecord.fuel_type == fuel_type)
    if body_type is not None:
        filters.append(VehicleRecord.body_type == body_type)
    if transmission is not None:
        filters.append(VehicleRecord.transmission == transmission)
    if min_price is not None:
        filters.append(VehicleRecord.price_try >= min_price)
    if max_price is not None:
        filters.append(VehicleRecord.price_try <= max_price)

    count_stmt = select(func.count()).select_from(VehicleRecord)
    if filters:
        count_stmt = count_stmt.where(*filters)
    total = int(db.scalar(count_stmt) or 0)

    items_stmt = select(VehicleRecord)
    if filters:
        items_stmt = items_stmt.where(*filters)
    items_stmt = items_stmt.order_by(VehicleRecord.id.asc()).offset(offset).limit(limit)

    records = db.scalars(items_stmt).all()
    items = [Vehicle.model_validate(record) for record in records]
    return VehicleListResponse(total=total, items=items)


def get_vehicle_by_id(db: Session, vehicle_id: int) -> Vehicle | None:
    """Return a single vehicle by its catalogue ID, or None if not found."""
    record = db.get(VehicleRecord, vehicle_id)
    if record is None:
        return None
    return Vehicle.model_validate(record)
