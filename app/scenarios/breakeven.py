"""Break-even km between two vehicles (T53, M6, FR-12).

Question answered: the more expensive car may be cheaper to run. After how many km does
the saved energy cost pay back the price difference? If it never does, the result says so.

Reuses M5's ``annual_cost_for_vehicle`` for the energy cost (no formula is duplicated here)
and ``build_prices`` so the numbers match the Scenario Lab sliders. Pure and deterministic
(NFR-01). Missing consumption data is never estimated (NFR-04).
"""

from __future__ import annotations

from typing import List, Optional

from app.cost.calculator import EnergyPrices, annual_cost_for_vehicle
from app.engine.service import load_catalog_vehicles
from app.scenarios.schemas import BreakEvenResult, BreakEvenVehicle
from app.scenarios.service import DEFAULT_ANNUAL_KM, build_prices
from app.schemas.vehicle import Vehicle


class VehiclesNotFoundError(Exception):
    """Raised when a requested vehicle ID is not in the catalogue."""

    def __init__(self, missing_ids: List[int]) -> None:
        self.missing_ids = missing_ids
        super().__init__(f"Vehicles not found: {sorted(missing_ids)}")


def energy_cost_per_km(vehicle: Vehicle, prices: EnergyPrices) -> Optional[float]:
    """Energy cost per km (TRY), or None if the vehicle has no consumption value."""
    cost_100km = annual_cost_for_vehicle(
        vehicle.fuel_type,
        100,
        vehicle.consumption_l_100km,
        vehicle.consumption_kwh_100km,
        prices,
    )
    return None if cost_100km is None else cost_100km / 100


def _summary(vehicle: Vehicle, per_km: Optional[float]) -> BreakEvenVehicle:
    return BreakEvenVehicle(
        id=vehicle.id,
        brand=vehicle.brand,
        model=vehicle.model,
        variant=vehicle.variant,
        fuel_type=str(vehicle.fuel_type),
        price_try=vehicle.price_try,
        energy_cost_per_km_try=None if per_km is None else round(per_km, 4),
    )


def calculate_break_even(
    vehicle_a: Vehicle,
    vehicle_b: Vehicle,
    annual_km: int = DEFAULT_ANNUAL_KM,
    fuel_price_try: Optional[float] = None,
    electricity_price_try: Optional[float] = None,
) -> BreakEvenResult:
    """Break-even km of the pricier vehicle against the cheaper one."""
    prices = build_prices(fuel_price_try, electricity_price_try)
    per_km_a = energy_cost_per_km(vehicle_a, prices)
    per_km_b = energy_cost_per_km(vehicle_b, prices)
    price_diff = abs(vehicle_a.price_try - vehicle_b.price_try)

    common = {
        "vehicle_a": _summary(vehicle_a, per_km_a),
        "vehicle_b": _summary(vehicle_b, per_km_b),
        "price_difference_try": price_diff,
        "annual_km_used": annual_km,
        "fuel_price_try_used": round(prices.petrol_per_l, 2),
        "diesel_price_try_used": round(prices.diesel_per_l, 2),
        "electricity_price_try_used": prices.electricity_per_kwh,
    }

    if price_diff == 0:
        pricier, cheaper = None, None
    elif vehicle_a.price_try > vehicle_b.price_try:
        pricier, cheaper = (vehicle_a, per_km_a), (vehicle_b, per_km_b)
    else:
        pricier, cheaper = (vehicle_b, per_km_b), (vehicle_a, per_km_a)
    pricier_id = None if pricier is None else pricier[0].id

    if per_km_a is None or per_km_b is None:
        return BreakEvenResult(
            status="missing_consumption", pricier_vehicle_id=pricier_id, **common
        )
    if pricier is None or cheaper is None:
        return BreakEvenResult(status="no_price_difference", pricier_vehicle_id=None, **common)

    saving_per_km = cheaper[1] - pricier[1]  # what the pricier car saves per km
    if saving_per_km <= 0:
        return BreakEvenResult(
            status="never",
            pricier_vehicle_id=pricier_id,
            saving_per_km_try=round(saving_per_km, 4),
            **common,
        )

    km = price_diff / saving_per_km
    return BreakEvenResult(
        status="ok",
        pricier_vehicle_id=pricier_id,
        saving_per_km_try=round(saving_per_km, 4),
        break_even_km=int(km + 0.5),
        break_even_years=round(km / annual_km, 1),
        **common,
    )


def break_even_for_ids(
    id_a: int,
    id_b: int,
    annual_km: int = DEFAULT_ANNUAL_KM,
    fuel_price_try: Optional[float] = None,
    electricity_price_try: Optional[float] = None,
    vehicles: Optional[List[Vehicle]] = None,
) -> BreakEvenResult:
    """Look both vehicles up in the catalogue and calculate. Raises VehiclesNotFoundError."""
    pool = vehicles if vehicles is not None else load_catalog_vehicles()
    by_id = {v.id: v for v in pool}
    missing = [i for i in (id_a, id_b) if i not in by_id]
    if missing:
        raise VehiclesNotFoundError(missing)
    return calculate_break_even(
        by_id[id_a], by_id[id_b], annual_km, fuel_price_try, electricity_price_try
    )
