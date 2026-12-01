"""Tests for the break-even km calculation and GET /api/scenarios/break-even (T53).

All numbers are hand-calculable. The cars are copies of one fixture vehicle with fixed
price, fuel type and consumption, so the tests do not depend on ``data/vehicles.csv``.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import service as engine_service
from app.main import app
from app.scenarios import breakeven
from app.scenarios.breakeven import (
    VehiclesNotFoundError,
    break_even_for_ids,
    calculate_break_even,
    energy_cost_per_km,
)
from app.scenarios.service import DEFAULT_DIESEL_PER_L, DEFAULT_PETROL_PER_L, build_prices

FIXTURE_CSV = Path(__file__).parent / "fixtures" / "sample_vehicles.csv"


@pytest.fixture(scope="module")
def template():
    return engine_service.load_catalog_vehicles(FIXTURE_CSV)[0]


def _car(template, vid, price, fuel="petrol", l100=None, kwh100=None):
    return template.model_copy(
        update={
            "id": vid,
            "price_try": price,
            "fuel_type": fuel,
            "consumption_l_100km": l100,
            "consumption_kwh_100km": kwh100,
        }
    )


@pytest.fixture()
def cars(template):
    return {
        # Petrol 6 L/100 km and a pricier petrol car that burns 4 L/100 km.
        "thirsty": _car(template, 101, 1_000_000, "petrol", l100=6.0),
        "frugal": _car(template, 102, 1_600_000, "petrol", l100=4.0),
        # Pricier but thirstier than "thirsty".
        "worse": _car(template, 103, 1_300_000, "petrol", l100=7.0),
        "same_price": _car(template, 104, 1_000_000, "petrol", l100=5.0),
        "no_data": _car(template, 105, 1_100_000, "petrol", l100=None),
        "ev": _car(template, 106, 1_800_000, "electric", kwh100=15.0),
        "diesel": _car(template, 107, 1_200_000, "diesel", l100=5.0),
    }


@pytest.fixture()
def client(monkeypatch, cars):
    pool = list(cars.values())
    monkeypatch.setattr(breakeven, "load_catalog_vehicles", lambda *a, **k: list(pool))
    return TestClient(app)


# --- calculation -------------------------------------------------------------------
def test_break_even_km_is_price_difference_divided_by_saving_per_km(cars):
    # petrol 100 TL/L: thirsty 6.0 TL/km, frugal 4.0 TL/km -> saves 2.0 TL/km.
    r = calculate_break_even(cars["thirsty"], cars["frugal"], fuel_price_try=100)
    assert r.status == "ok"
    assert r.price_difference_try == 600_000
    assert r.saving_per_km_try == 2.0
    assert r.break_even_km == 300_000
    assert r.pricier_vehicle_id == 102


def test_result_does_not_depend_on_the_argument_order(cars):
    ab = calculate_break_even(cars["thirsty"], cars["frugal"], fuel_price_try=100)
    ba = calculate_break_even(cars["frugal"], cars["thirsty"], fuel_price_try=100)
    assert (ab.status, ab.break_even_km, ab.pricier_vehicle_id) == (
        ba.status,
        ba.break_even_km,
        ba.pricier_vehicle_id,
    )
    assert ba.vehicle_a.id == 102 and ba.vehicle_b.id == 101  # request order is kept


def test_default_prices_are_used_when_no_override_is_given(cars):
    r = calculate_break_even(cars["thirsty"], cars["frugal"])
    expected_saving = (6.0 - 4.0) / 100 * DEFAULT_PETROL_PER_L
    assert r.saving_per_km_try == pytest.approx(expected_saving, abs=1e-4)
    assert r.break_even_km == round(600_000 / expected_saving)
    assert r.fuel_price_try_used == DEFAULT_PETROL_PER_L


def test_years_depend_on_annual_km_but_break_even_km_does_not(cars):
    low = calculate_break_even(cars["thirsty"], cars["frugal"], 10_000, fuel_price_try=100)
    high = calculate_break_even(cars["thirsty"], cars["frugal"], 30_000, fuel_price_try=100)
    assert low.break_even_km == high.break_even_km == 300_000
    assert low.break_even_years == 30.0
    assert high.break_even_years == 10.0
    assert (low.annual_km_used, high.annual_km_used) == (10_000, 30_000)


def test_pricier_car_that_costs_more_to_run_never_pays_back(cars):
    r = calculate_break_even(cars["thirsty"], cars["worse"])
    assert r.status == "never"
    assert r.break_even_km is None and r.break_even_years is None
    assert r.saving_per_km_try < 0
    assert r.pricier_vehicle_id == 103


def test_equal_running_cost_never_pays_back(template):
    a = _car(template, 1, 1_000_000, "petrol", l100=5.0)
    b = _car(template, 2, 1_500_000, "petrol", l100=5.0)
    r = calculate_break_even(a, b)
    assert r.status == "never"
    assert r.saving_per_km_try == 0.0


def test_equal_prices_have_nothing_to_pay_back(cars):
    r = calculate_break_even(cars["thirsty"], cars["same_price"])
    assert r.status == "no_price_difference"
    assert r.price_difference_try == 0
    assert r.pricier_vehicle_id is None
    assert r.break_even_km is None


def test_missing_consumption_is_never_estimated(cars):
    r = calculate_break_even(cars["thirsty"], cars["no_data"])
    assert r.status == "missing_consumption"
    assert r.break_even_km is None and r.saving_per_km_try is None
    assert r.vehicle_b.energy_cost_per_km_try is None
    assert r.vehicle_a.energy_cost_per_km_try is not None


def test_electric_car_uses_the_electricity_price(cars):
    # thirsty petrol: 6 L at 100 TL = 6.0 TL/km. EV: 15 kWh at 10 TL = 1.5 TL/km.
    r = calculate_break_even(
        cars["thirsty"], cars["ev"], fuel_price_try=100, electricity_price_try=10
    )
    assert r.vehicle_b.energy_cost_per_km_try == 1.5
    assert r.saving_per_km_try == 4.5
    assert r.price_difference_try == 800_000
    assert r.break_even_km == round(800_000 / 4.5)


def test_electricity_price_override_moves_the_break_even_point(cars):
    cheap = calculate_break_even(cars["thirsty"], cars["ev"], electricity_price_try=5)
    dear = calculate_break_even(cars["thirsty"], cars["ev"], electricity_price_try=20)
    assert cheap.break_even_km < dear.break_even_km


def test_diesel_uses_the_diesel_price_derived_from_petrol(cars):
    prices = build_prices(None)
    assert energy_cost_per_km(cars["diesel"], prices) == pytest.approx(
        5.0 / 100 * DEFAULT_DIESEL_PER_L
    )
    doubled = build_prices(DEFAULT_PETROL_PER_L * 2)
    assert energy_cost_per_km(cars["diesel"], doubled) == pytest.approx(
        2 * 5.0 / 100 * DEFAULT_DIESEL_PER_L
    )


def test_calculation_is_deterministic(cars):
    first = calculate_break_even(cars["thirsty"], cars["frugal"])
    second = calculate_break_even(cars["thirsty"], cars["frugal"])
    assert first == second


def test_lookup_by_id_and_unknown_ids(cars):
    pool = list(cars.values())
    r = break_even_for_ids(101, 102, vehicles=pool, fuel_price_try=100)
    assert r.break_even_km == 300_000
    with pytest.raises(VehiclesNotFoundError) as exc:
        break_even_for_ids(101, 999, vehicles=pool)
    assert exc.value.missing_ids == [999]


# --- API ---------------------------------------------------------------------------
URL = "/api/scenarios/break-even"


def test_api_success_shape(client):
    res = client.get(URL, params={"vehicle_a": 101, "vehicle_b": 102, "fuel_price_try": 100})
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["break_even_km"] == 300_000
    assert body["break_even_years"] == 20.0
    assert body["annual_km_used"] == 15_000
    assert body["vehicle_a"]["id"] == 101 and body["vehicle_b"]["id"] == 102
    assert {"diesel_price_try_used", "electricity_price_try_used"} <= set(body)


def test_api_never_status_is_a_normal_200(client):
    res = client.get(URL, params={"vehicle_a": 101, "vehicle_b": 103})
    assert res.status_code == 200
    assert res.json()["status"] == "never"
    assert res.json()["break_even_km"] is None


def test_api_unknown_vehicle_is_404(client):
    res = client.get(URL, params={"vehicle_a": 101, "vehicle_b": 999})
    assert res.status_code == 404
    assert "999" in res.json()["detail"]


def test_api_same_vehicle_twice_is_422(client):
    assert client.get(URL, params={"vehicle_a": 101, "vehicle_b": 101}).status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"vehicle_a": 101},  # vehicle_b missing
        {"vehicle_a": 0, "vehicle_b": 102},
        {"vehicle_a": "x", "vehicle_b": 102},
        {"vehicle_a": 101, "vehicle_b": 102, "annual_km": 999},
        {"vehicle_a": 101, "vehicle_b": 102, "annual_km": 200_001},
        {"vehicle_a": 101, "vehicle_b": 102, "fuel_price_try": 0},
        {"vehicle_a": 101, "vehicle_b": 102, "fuel_price_try": 1_001},
        {"vehicle_a": 101, "vehicle_b": 102, "electricity_price_try": 0},
    ],
)
def test_api_rejects_invalid_query(client, params):
    assert client.get(URL, params=params).status_code == 422


@pytest.mark.parametrize(
    "params",
    [
        {"annual_km": 1_000},
        {"annual_km": 200_000},
        {"fuel_price_try": 0.01},
        {"fuel_price_try": 1_000},
        {"electricity_price_try": 1_000},
    ],
)
def test_api_accepts_boundary_values(client, params):
    res = client.get(URL, params={"vehicle_a": 101, "vehicle_b": 102, **params})
    assert res.status_code == 200
