"""Tests for SQLAlchemy models and CSV-to-SQLite seed validation (T04)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from sqlalchemy import select

from app.config import DATA_DIR
from app.db.models import VehicleRecord
from app.db.seed import SeedValidationError, seed_from_csv
from app.db.session import create_engine_from_url, get_session_factory
from app.schemas.vehicle import VEHICLE_CSV_COLUMNS, Vehicle


def _write_csv(
    path: Path,
    rows: list[dict[str, str]],
    fieldnames: tuple[str, ...] = VEHICLE_CSV_COLUMNS,
) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    return path


def _valid_row(**overrides: str) -> dict[str, str]:
    base = {
        "id": "10",
        "brand": "Toyota",
        "model": "Corolla",
        "variant": "1.8 Hybrid",
        "year": "2026",
        "body_type": "sedan",
        "fuel_type": "hybrid",
        "transmission": "automatic",
        "consumption_l_100km": "4.5",
        "consumption_kwh_100km": "",
        "range_km": "",
        "power_hp": "140",
        "seats": "5",
        "trunk_l": "471",
        "euro_ncap_stars": "5",
        "price_try": "2968000",
        "price_checked_at": "2026-11-19",
        "spec_source_url": "https://www.toyota.com.tr/corolla",
        "price_source_url": "https://www.toyota.com.tr/fiyat-listesi",
    }
    base.update(overrides)
    return base


def test_seed_real_vehicles_csv_creates_sqlite_records(tmp_path: Path) -> None:
    db_path = tmp_path / "test_automatch.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    real_csv = DATA_DIR / "vehicles.csv"

    seeded_count = seed_from_csv(csv_path=real_csv, database_url=db_url)
    assert seeded_count >= 10
    assert db_path.exists()

    engine = create_engine_from_url(db_url)
    session_factory = get_session_factory(engine)
    with session_factory() as session:
        records = session.scalars(select(VehicleRecord).order_by(VehicleRecord.id)).all()
        assert len(records) == seeded_count
        converted = [Vehicle.model_validate(record) for record in records]
        assert converted[0].id == records[0].id
        assert all(v.spec_source_url.startswith("http") for v in converted)


def test_seed_is_idempotent(tmp_path: Path) -> None:
    db_url = f"sqlite:///{(tmp_path / 'idempotent.db').as_posix()}"
    csv_file = _write_csv(tmp_path / "vehicles.csv", [_valid_row(id="2"), _valid_row(id="3")])

    first = seed_from_csv(csv_path=csv_file, database_url=db_url)
    second = seed_from_csv(csv_path=csv_file, database_url=db_url)
    assert first == 2
    assert second == 2

    engine = create_engine_from_url(db_url)
    with get_session_factory(engine)() as session:
        assert len(session.scalars(select(VehicleRecord)).all()) == 2


@pytest.mark.parametrize(
    "bad_overrides",
    [
        {"spec_source_url": ""},
        {"price_source_url": ""},
        {"price_checked_at": ""},
        {"fuel_type": "lpg"},
        {"body_type": "coupe"},
        {"transmission": "cvt"},
    ],
)
def test_seed_rejects_missing_source_or_invalid_enum(
    tmp_path: Path, bad_overrides: dict[str, str]
) -> None:
    db_path = tmp_path / "invalid.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    csv_file = _write_csv(tmp_path / "bad.csv", [_valid_row(**bad_overrides)])

    with pytest.raises(SeedValidationError):
        seed_from_csv(csv_path=csv_file, database_url=db_url)

    assert not db_path.exists()


def test_seed_rejects_duplicate_ids(tmp_path: Path) -> None:
    db_url = f"sqlite:///{(tmp_path / 'dup.db').as_posix()}"
    csv_file = _write_csv(tmp_path / "dup.csv", [_valid_row(id="5"), _valid_row(id="5")])

    with pytest.raises(SeedValidationError, match="duplicate vehicle id=5"):
        seed_from_csv(csv_path=csv_file, database_url=db_url)


def test_seed_rejects_wrong_csv_header(tmp_path: Path) -> None:
    db_url = f"sqlite:///{(tmp_path / 'header.db').as_posix()}"
    csv_file = _write_csv(
        tmp_path / "bad_header.csv",
        [_valid_row()],
        fieldnames=VEHICLE_CSV_COLUMNS[:-1],
    )

    with pytest.raises(SeedValidationError, match="CSV header mismatch"):
        seed_from_csv(csv_path=csv_file, database_url=db_url)
