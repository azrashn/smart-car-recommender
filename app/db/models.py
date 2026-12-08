"""SQLAlchemy ORM models for the vehicle catalogue (T04)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import Date, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


class VehicleRecord(Base):
    """ORM representation of a single vehicle variant (matches ``app.schemas.vehicle.Vehicle``)."""

    __tablename__ = "vehicles"

    # Identity
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    brand: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    variant: Mapped[str] = mapped_column(String(100), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)

    # Categories (hard filters)
    body_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    fuel_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    transmission: Mapped[str] = mapped_column(String(20), nullable=False, index=True)

    # Energy (WLTP combined)
    consumption_l_100km: Mapped[float | None] = mapped_column(Float, nullable=True)
    consumption_kwh_100km: Mapped[float | None] = mapped_column(Float, nullable=True)
    range_km: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Specs used for scoring
    power_hp: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seats: Mapped[int] = mapped_column(Integer, nullable=False)
    trunk_l: Mapped[int | None] = mapped_column(Integer, nullable=True)
    euro_ncap_stars: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Price and provenance
    price_try: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    price_checked_at: Mapped[dt.date] = mapped_column(Date, nullable=False)
    spec_source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    price_source_url: Mapped[str] = mapped_column(String(500), nullable=False)
