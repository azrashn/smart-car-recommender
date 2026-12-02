"""CSV-to-SQLite validation and seed script for the vehicle catalogue (T04).

Run from the project root::

    python -m app.db.seed
"""

from __future__ import annotations

import csv
import logging
import sys
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import Engine, delete

from app.config import get_settings
from app.db.models import VehicleRecord
from app.db.session import create_engine_from_url, get_engine, get_session_factory, init_db
from app.schemas.vehicle import VEHICLE_CSV_COLUMNS, Vehicle

logger = logging.getLogger(__name__)


class SeedValidationError(ValueError):
    """Raised when the vehicles CSV fails header, uniqueness or schema validation."""


def load_and_validate_vehicles(csv_path: Path) -> list[Vehicle]:
    """Read ``csv_path``, validate header and every row against ``Vehicle``, and return models."""
    if not csv_path.exists():
        raise FileNotFoundError(f"Vehicles CSV not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = tuple(reader.fieldnames or ())
        if fieldnames != VEHICLE_CSV_COLUMNS:
            raise SeedValidationError(
                f"CSV header mismatch in {csv_path}: expected {VEHICLE_CSV_COLUMNS}, got {fieldnames}"
            )

        vehicles: list[Vehicle] = []
        seen_ids: set[int] = set()

        for row_num, raw_row in enumerate(reader, start=2):
            if None in raw_row:
                raise SeedValidationError(
                    f"Row {row_num}: extra columns found beyond expected {len(VEHICLE_CSV_COLUMNS)} fields"
                )
            try:
                vehicle = Vehicle.model_validate(raw_row)
            except ValidationError as exc:
                raise SeedValidationError(
                    f"Row {row_num} (id={raw_row.get('id')!r}) failed validation: {exc}"
                ) from exc

            if vehicle.id in seen_ids:
                raise SeedValidationError(f"Row {row_num}: duplicate vehicle id={vehicle.id}")
            seen_ids.add(vehicle.id)
            vehicles.append(vehicle)

    if not vehicles:
        raise SeedValidationError(f"Vehicles CSV contains no data rows: {csv_path}")

    return vehicles


def seed_from_csv(
    csv_path: Path | None = None,
    database_url: str | None = None,
    engine: Engine | None = None,
) -> int:
    """Validate ``csv_path`` and load all vehicles into SQLite idempotently.

    Returns the number of seeded vehicle rows.
    """
    settings = get_settings()
    resolved_csv = csv_path if csv_path is not None else settings.vehicles_csv_path
    vehicles = load_and_validate_vehicles(resolved_csv)

    target_engine = engine
    if target_engine is None:
        resolved_url = database_url if database_url is not None else settings.database_url
        target_engine = create_engine_from_url(resolved_url)

    init_db(target_engine)
    session_factory = get_session_factory(target_engine)

    with session_factory.begin() as session:
        session.execute(delete(VehicleRecord))
        session.add_all([VehicleRecord(**vehicle.model_dump()) for vehicle in vehicles])

    return len(vehicles)


def sync_catalog_from_csv() -> int | None:
    """Reload the catalogue table from ``data/vehicles.csv`` (called at application startup).

    Keeps ``/api/vehicles`` in step with the CSV that ``/api/recommendations`` reads.
    ``seed_from_csv`` validates the whole file before deleting anything, so a missing or
    invalid CSV leaves the existing rows untouched: the error is logged and the app still
    starts. Returns the number of loaded vehicles, or ``None`` when nothing was reloaded.
    """
    settings = get_settings()
    try:
        count = seed_from_csv(csv_path=settings.vehicles_csv_path, engine=get_engine())
    except (FileNotFoundError, SeedValidationError) as exc:
        logger.error("Vehicle catalogue not reloaded from %s: %s", settings.vehicles_csv_path, exc)
        return None
    logger.info(
        "Vehicle catalogue reloaded: %d vehicles from %s", count, settings.vehicles_csv_path
    )
    return count


def main() -> int:
    """CLI entrypoint for ``python -m app.db.seed``."""
    settings = get_settings()
    try:
        count = seed_from_csv(
            csv_path=settings.vehicles_csv_path,
            database_url=settings.database_url,
        )
    except (FileNotFoundError, SeedValidationError) as exc:
        print(f"Seed failed: {exc}", file=sys.stderr)
        return 1

    print(f"Seeded {count} vehicles from {settings.vehicles_csv_path} into {settings.database_url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
