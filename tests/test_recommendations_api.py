"""Tests for POST /api/recommendations endpoint and service (T25)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.engine.service import generate_recommendations, load_catalog_vehicles
from app.main import create_app
from app.schemas.preference import Preference
from app.schemas.recommendation import ConflictReport, RecommendationResult


@pytest.fixture
def client() -> TestClient:
    get_settings.cache_clear()
    return TestClient(create_app())


def test_load_catalog_vehicles_reads_production_data() -> None:
    """load_catalog_vehicles must load data/vehicles.csv, not tests/fixtures/."""
    vehicles = load_catalog_vehicles()
    assert len(vehicles) >= 10
    # Production data/vehicles.csv contains Togg T10X; sample_vehicles.csv does not
    assert any(v.brand == "Togg" for v in vehicles)


def test_post_recommendations_endpoint_returns_top_5(client: TestClient) -> None:
    """POST /api/recommendations is registered in app.main and returns up to 5 cars."""
    payload = {
        "budget_max_try": 3_000_000,
        "transmission": "automatic",
        "min_seats": 5,
        "priorities": {
            "fuel_economy": "high",
            "budget_fit": "medium",
            "safety": "high",
        },
    }
    response = client.post("/api/recommendations", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    assert body["total_matches"] > 0
    assert 1 <= len(body["recommendations"]) <= 5
    assert body["weights_used"]["fuel_economy"] == 3
    assert body["weights_used"]["budget_fit"] == 2
    assert body["weights_used"]["safety"] == 3

    for rec in body["recommendations"]:
        assert 0.0 <= rec["score"] <= 100.0
        assert len(rec["strengths"]) > 0
        assert rec["explanation"]
        # T40 / FR-11: estimated_annual_cost_try is calculated for cars with valid consumption
        if rec["estimated_annual_cost_try"] is not None:
            assert rec["estimated_annual_cost_try"] > 0


@pytest.mark.parametrize(
    "invalid_payload",
    [
        {},  # missing required budget_max_try
        {"budget_max_try": -500_000},  # negative budget
        {"budget_max_try": 2_000_000, "unknown_field": "abc"},  # extra="forbid"
        {"budget_max_try": 1_500_000, "budget_min_try": 2_000_000},  # min > max
        {"budget_max_try": 2_000_000, "min_seats": 1},  # below min_seats=2
    ],
)
def test_post_recommendations_rejects_invalid_input_with_422(
    client: TestClient,
    invalid_payload: dict,
) -> None:
    """Router validates body with Preference schema and returns 422 on bad input."""
    response = client.post("/api/recommendations", json=invalid_payload)
    assert response.status_code == 422


def test_post_recommendations_conflict_report(client: TestClient) -> None:
    """Unsatisfiable constraints return ConflictReport with actionable suggestions."""
    payload = {
        "budget_max_try": 2_050_000,
        "fuel_types": ["electric"],
        "body_types": ["sedan"],
    }
    response = client.post("/api/recommendations", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "conflict"
    assert body["has_conflict"] is True
    assert "budget_max" in body["conflicting_constraints"]
    assert "fuel_types" in body["conflicting_constraints"]
    assert "body_types" in body["conflicting_constraints"]
    assert len(body["suggestions"]) > 0
    assert body["suggestions"][0]["additional_matches_unlocked"] >= 1
    assert any(s["constraint"] == "fuel_types" for s in body["suggestions"])
    assert any(s["constraint"] == "body_types" for s in body["suggestions"])


def test_min_seats_hard_filter_is_applied(client: TestClient) -> None:
    """Preference.min_seats must be mapped via hard_filter_criteria() and filter vehicles."""
    # With a 2 M TL budget the largest affordable vehicles in data/vehicles.csv have
    # 7 seats (the 9-seaters cost more) -> min_seats=8 yields conflict
    payload = {
        "budget_max_try": 2_000_000,
        "min_seats": 8,
    }
    response = client.post("/api/recommendations", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "conflict"
    assert "seats_min" in body["conflicting_constraints"]
    assert any(s["constraint"] == "seats_min" for s in body["suggestions"])


def test_missing_data_is_none_not_zero_in_score_breakdown() -> None:
    """NFR-04: Missing vehicle fields (e.g. trunk_l=None) must be None in ScoreBreakdown, not 0.0."""
    vehicles = load_catalog_vehicles()
    # Opel Corsa in data/vehicles.csv has trunk_l=None and euro_ncap_stars=None
    pref = Preference(budget_max_try=1_600_000, transmission="manual", body_types=["hatchback"])
    result = generate_recommendations(pref, vehicles=vehicles)

    assert isinstance(result, RecommendationResult)
    corsa = next((r for r in result.recommendations if r.model == "Corsa"), None)
    assert corsa is not None
    assert corsa.score_breakdown.interior_space is None
    assert corsa.score_breakdown.safety is None
    assert corsa.scored_criteria_count == 3
    assert corsa.total_criteria_count == 5


def test_service_uses_full_catalogue_bounds_not_filtered_subset() -> None:
    """Filtering down to the cheapest vehicles must keep their full-catalogue sub-scores."""
    vehicles = load_catalog_vehicles()
    cheapest_price = min(v.price_try for v in vehicles)
    # Narrow filter: only the cheapest price point stays (catalogue-size independent).
    res_single = generate_recommendations(
        Preference(budget_max_try=cheapest_price), vehicles=vehicles
    )
    assert isinstance(res_single, RecommendationResult)
    assert 1 <= res_single.total_matches < len(vehicles)

    res_all = generate_recommendations(Preference(budget_max_try=10_000_000), vehicles=vehicles)
    assert isinstance(res_all, RecommendationResult)
    all_by_id = {r.vehicle_id: r for r in res_all.recommendations}

    # Bounds come from the whole catalogue, so a narrowed run must not renormalise to 0/100.
    for item in res_single.recommendations:
        assert item.score_breakdown.performance is not None
        # A re-normalised single-vehicle subset would score exactly 100.
        assert item.score_breakdown.performance < 100.0
        full = next(v for v in vehicles if v.id == item.vehicle_id)
        assert full.price_try == cheapest_price
        if item.vehicle_id in all_by_id:
            assert (
                item.score_breakdown.performance
                == all_by_id[item.vehicle_id].score_breakdown.performance
            )


def test_service_accepts_preference_instance() -> None:
    """generate_recommendations works directly with a validated Preference object."""
    vehicles = load_catalog_vehicles()
    pref = Preference(budget_max_try=2_500_000)
    result = generate_recommendations(pref, vehicles=vehicles)

    assert isinstance(result, (RecommendationResult, ConflictReport))
    assert isinstance(result, RecommendationResult)
    assert len(result.recommendations) == 5


def test_english_language_support(client: TestClient) -> None:
    """When language='en', strengths, weaknesses, explanations, and conflict reports are in English."""
    # 1. Success case via endpoint (compatible with M4 router override on explanation)
    payload = {
        "budget_max_try": 3_000_000,
        "language": "en",
    }
    response = client.post("/api/recommendations", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "success"
    first = body["recommendations"][0]
    assert first["explanation"]
    en_strength_markers = (
        "High fuel/energy efficiency",
        "High price advantage within budget",
        "Spacious boot and passenger room",
        "Strong engine performance",
        "5-star Euro NCAP safety rating",
        "Balanced overall features",
    )
    assert any(s in en_strength_markers for s in first["strengths"])

    # M3 service-level fallback template explanation in English
    service_result = generate_recommendations(Preference.model_validate(payload))
    assert isinstance(service_result, RecommendationResult)
    assert "is the most balanced option matching your criteria" in (
        service_result.recommendations[0].explanation or ""
    )

    # 2. Conflict case with English (endpoint + service fallback)
    conflict_payload = {
        "budget_max_try": 500_000,
        "fuel_types": ["electric"],
        "language": "en",
    }
    conflict_res = client.post("/api/recommendations", json=conflict_payload)
    assert conflict_res.status_code == 200
    conflict_body = conflict_res.json()
    assert conflict_body["status"] == "conflict"
    assert "No vehicles matched" in conflict_body["reason"]
    assert conflict_body["explanation"]
    assert any("unlocks" in s["message"] for s in conflict_body["suggestions"])

    service_conflict = generate_recommendations(Preference.model_validate(conflict_payload))
    assert isinstance(service_conflict, ConflictReport)
    assert "The combination of criteria selected" in (service_conflict.explanation or "")


def _make_vehicle_dict(**overrides: object) -> dict:
    base = {
        "id": 1,
        "brand": "TestBrand",
        "model": "TestModel",
        "variant": "1.0",
        "year": 2025,
        "price_try": 1_500_000,
        "body_type": "hatchback",
        "fuel_type": "petrol",
        "transmission": "automatic",
        "power_hp": 110,
        "consumption_l_100km": 6.0,
        "consumption_kwh_100km": None,
        "trunk_l": 350,
        "seats": 5,
        "euro_ncap_stars": 5,
    }
    base.update(overrides)
    return base


def test_estimated_annual_cost_calculation_and_scaling() -> None:
    """T40: Verify exact TRY values for petrol & electric, default 15k km, scaling, and missing consumption."""
    vehicles = [
        _make_vehicle_dict(
            id=1,
            model="PetrolCar",
            fuel_type="petrol",
            consumption_l_100km=6.0,
            consumption_kwh_100km=None,
        ),
        _make_vehicle_dict(
            id=2,
            model="ElectricCar",
            fuel_type="electric",
            consumption_l_100km=None,
            consumption_kwh_100km=19.7,
        ),
        _make_vehicle_dict(
            id=3,
            model="MissingConsCar",
            fuel_type="petrol",
            consumption_l_100km=None,
            consumption_kwh_100km=None,
        ),
    ]

    from app.cost.defaults import DEFAULT_ANNUAL_KM, DEFAULT_ENERGY_PRICES

    # 1. Default annual_km = DEFAULT_ANNUAL_KM (15,000)
    pref_default = Preference(budget_max_try=2_000_000)
    res_default = generate_recommendations(pref_default, vehicles=vehicles)
    assert isinstance(res_default, RecommendationResult)

    by_model = {r.model: r for r in res_default.recommendations}
    expected_petrol = round(DEFAULT_ANNUAL_KM / 100 * 6.0 * DEFAULT_ENERGY_PRICES.petrol_per_l, 2)
    expected_electric = round(
        DEFAULT_ANNUAL_KM / 100 * 19.7 * DEFAULT_ENERGY_PRICES.electricity_per_kwh, 2
    )
    assert by_model["PetrolCar"].estimated_annual_cost_try == expected_petrol
    assert by_model["ElectricCar"].estimated_annual_cost_try == expected_electric
    # Missing consumption -> None
    assert by_model["MissingConsCar"].estimated_annual_cost_try is None

    # 2. Explicit annual_km = 30,000 scales proportionally (2x)
    pref_scaled = Preference(budget_max_try=2_000_000, annual_km=30_000)
    res_scaled = generate_recommendations(pref_scaled, vehicles=vehicles)
    assert isinstance(res_scaled, RecommendationResult)
    by_model_scaled = {r.model: r for r in res_scaled.recommendations}
    assert by_model_scaled["PetrolCar"].estimated_annual_cost_try == round(
        30_000 / 100 * 6.0 * DEFAULT_ENERGY_PRICES.petrol_per_l, 2
    )
    assert by_model_scaled["ElectricCar"].estimated_annual_cost_try == round(
        30_000 / 100 * 19.7 * DEFAULT_ENERGY_PRICES.electricity_per_kwh, 2
    )


def test_estimated_annual_cost_handles_invalid_inputs_gracefully() -> None:
    """Invalid fuel_type or non-finite consumption must yield None instead of raising ValueError (500)."""
    vehicles = [
        _make_vehicle_dict(id=1, model="LpgCar", fuel_type="lpg", consumption_l_100km=7.0),
        _make_vehicle_dict(
            id=2, model="InfConsCar", fuel_type="petrol", consumption_l_100km=float("inf")
        ),
    ]
    pref = Preference(budget_max_try=2_000_000)
    result = generate_recommendations(pref, vehicles=vehicles)
    assert isinstance(result, RecommendationResult)
    for rec in result.recommendations:
        assert rec.estimated_annual_cost_try is None


def test_turkish_conflict_message_uses_dot_thousands_separator() -> None:
    """Turkish conflict message must format prices with dots (e.g., 1.820.000 TL)."""
    vehicles = [_make_vehicle_dict(id=1, price_try=2_101_000)]
    pref = Preference(budget_max_try=1_500_000, language="tr")
    result = generate_recommendations(pref, vehicles=vehicles)
    assert isinstance(result, ConflictReport)
    assert any("2.101.000 TL" in s.message for s in result.suggestions)


def test_budget_and_transmission_boundaries_in_recommendations() -> None:
    """T26: Exact budget boundaries (inclusive max/min) and transmission filter in generate_recommendations."""
    vehicles = [
        _make_vehicle_dict(id=1, model="BudgetManual", price_try=1_400_000, transmission="manual"),
        _make_vehicle_dict(id=2, model="BudgetAuto", price_try=1_400_000, transmission="automatic"),
        _make_vehicle_dict(id=3, model="OverBudget", price_try=1_400_001, transmission="manual"),
    ]

    # Exact budget_max_try=1_400_000 + manual -> only id=1
    pref = Preference(budget_max_try=1_400_000, transmission="manual")
    res = generate_recommendations(pref, vehicles=vehicles)
    assert isinstance(res, RecommendationResult)
    assert [r.vehicle_id for r in res.recommendations] == [1]

    # 1 TL below price -> ConflictReport
    pref_tight = Preference(budget_max_try=1_399_999, transmission="manual")
    res_tight = generate_recommendations(pref_tight, vehicles=vehicles)
    assert isinstance(res_tight, ConflictReport)


def test_recommendations_determinism_and_weight_sensitivity() -> None:
    """T26: Identical preferences yield identical results; shifting priorities changes ranking."""
    vehicles = [
        _make_vehicle_dict(
            id=1,
            model="EcoCar",
            price_try=1_400_000,
            fuel_type="electric",
            consumption_l_100km=None,
            consumption_kwh_100km=14.0,
            power_hp=110,
        ),
        _make_vehicle_dict(
            id=2,
            model="FastCar",
            price_try=2_400_000,
            fuel_type="petrol",
            consumption_l_100km=8.5,
            consumption_kwh_100km=None,
            power_hp=320,
        ),
    ]

    pref_eco = Preference(
        budget_max_try=3_000_000,
        priorities={"fuel_economy": "high", "budget_fit": "high", "performance": "low"},
    )
    run1 = generate_recommendations(pref_eco, vehicles=vehicles)
    run2 = generate_recommendations(pref_eco, vehicles=vehicles)
    assert isinstance(run1, RecommendationResult) and isinstance(run2, RecommendationResult)
    assert [(r.vehicle_id, r.score, r.rank) for r in run1.recommendations] == [
        (r.vehicle_id, r.score, r.rank) for r in run2.recommendations
    ]
    assert run1.recommendations[0].model == "EcoCar"

    pref_perf = Preference(
        budget_max_try=3_000_000,
        priorities={"fuel_economy": "low", "budget_fit": "low", "performance": "high"},
    )
    res_perf = generate_recommendations(pref_perf, vehicles=vehicles)
    assert isinstance(res_perf, RecommendationResult)
    assert res_perf.recommendations[0].model == "FastCar"


def test_estimated_annual_cost_uses_shared_cost_defaults() -> None:
    """Engine must use app.cost.defaults so /api/recommendations matches /api/compare."""
    from app.cost.calculator import annual_cost_for_vehicle
    from app.cost.defaults import DEFAULT_ANNUAL_KM, DEFAULT_ENERGY_PRICES

    diesel_car = _make_vehicle_dict(
        id=99,
        brand="Opel",
        model="Astra",
        fuel_type="diesel",
        consumption_l_100km=4.9,
        consumption_kwh_100km=None,
        price_try=2_350_000,
    )
    pref = Preference(budget_max_try=3_000_000)
    res = generate_recommendations(pref, vehicles=[diesel_car])
    assert isinstance(res, RecommendationResult)

    expected = round(
        annual_cost_for_vehicle("diesel", DEFAULT_ANNUAL_KM, 4.9, None, DEFAULT_ENERGY_PRICES),
        2,
    )
    assert res.recommendations[0].estimated_annual_cost_try == expected


def test_togg_t10x_not_flagged_as_low_engine_power() -> None:
    """Togg T10X (218 HP) must not be flagged as low engine power due to extreme HP outliers."""
    vehicles = load_catalog_vehicles()
    pref = Preference(
        budget_max_try=3_000_000,
        fuel_types=["electric"],
        body_types=["suv"],
    )
    res = generate_recommendations(pref, vehicles=vehicles)
    assert isinstance(res, RecommendationResult)

    togg = next((r for r in res.recommendations if r.brand == "Togg" and r.model == "T10X"), None)
    assert togg is not None
    assert togg.score_breakdown.performance is not None
    assert togg.score_breakdown.performance > 40.0
    assert "Düşük motor gücü" not in togg.weaknesses


def test_budget_fit_uses_user_budget_not_catalogue_max() -> None:
    """budget_fit scales against min(p_max, 2 * budget_max_try - p_min) so budget limit scores 50.0."""
    pool = [
        _make_vehicle_dict(id=1, model="Cheap", price_try=1_500_000),
        _make_vehicle_dict(id=2, model="AtBudget", price_try=3_000_000),
        _make_vehicle_dict(id=3, model="LuxuryOutlier", price_try=15_000_000),
    ]
    res = generate_recommendations(Preference(budget_max_try=3_000_000), vehicles=pool)
    assert isinstance(res, RecommendationResult)
    by_model = {r.model: r for r in res.recommendations}
    assert by_model["Cheap"].score_breakdown.budget_fit == 100.0
    assert by_model["AtBudget"].score_breakdown.budget_fit == 50.0


def test_budget_priority_still_shifts_top_5_at_3m_budget() -> None:
    """With 2 * budget_max_try - p_min scaling, changing budget_fit priority still affects top 5."""
    vehicles = load_catalog_vehicles()
    res_high_budget = generate_recommendations(
        Preference(
            budget_max_try=3_000_000,
            priorities={"budget_fit": "high", "performance": "low"},
        ),
        vehicles=vehicles,
    )
    res_low_budget = generate_recommendations(
        Preference(
            budget_max_try=3_000_000,
            priorities={"budget_fit": "low", "performance": "high"},
        ),
        vehicles=vehicles,
    )
    assert isinstance(res_high_budget, RecommendationResult)
    assert isinstance(res_low_budget, RecommendationResult)
    ids_high = [r.vehicle_id for r in res_high_budget.recommendations]
    ids_low = [r.vehicle_id for r in res_low_budget.recommendations]
    assert ids_high != ids_low
    avg_price_high = sum(r.price_try for r in res_high_budget.recommendations) / len(ids_high)
    avg_price_low = sum(r.price_try for r in res_low_budget.recommendations) / len(ids_low)
    assert avg_price_high < avg_price_low


def test_weight_zero_omitted_from_strengths_and_weaknesses() -> None:
    """Criteria with weight 0 ('Önemsiz') must not emit strengths/weaknesses or inflate counts."""
    from app.engine.service import _extract_strengths_and_weaknesses

    sub_scores = {
        "fuel_economy": 90.0,
        "safety": 100.0,
        "performance": 20.0,
        "budget_fit": 60.0,
        "interior_space": 60.0,
    }
    weights = {
        "fuel_economy": 2,
        "safety": 0,
        "performance": 0,
        "budget_fit": 2,
        "interior_space": 2,
    }
    strengths, weaknesses = _extract_strengths_and_weaknesses({}, sub_scores, weights=weights)
    assert "Yüksek yakıt/enerji verimliliği" in strengths
    assert "5 yıldızlı Euro NCAP güvenlik derecesi" not in strengths
    assert "Düşük motor gücü" not in weaknesses

    # All-zero weights fall back to equal weighting, so tags reappear
    all_zero = dict.fromkeys(weights, 0)
    s_all_zero, w_all_zero = _extract_strengths_and_weaknesses({}, sub_scores, weights=all_zero)
    assert "5 yıldızlı Euro NCAP güvenlik derecesi" in s_all_zero
    assert "Düşük motor gücü" in w_all_zero


def test_top_5_deduplicates_same_model_and_returns_all_matches() -> None:
    """recommendations keeps 1 best variant per (brand, model); all_matches returns every match."""
    pool = [
        _make_vehicle_dict(
            id=1, brand="Citroën", model="Berlingo", variant="Trim Low", power_hp=100, price_try=1_800_000
        ),
        _make_vehicle_dict(
            id=2, brand="Citroën", model="Berlingo", variant="Trim Best", power_hp=140, price_try=1_700_000
        ),
        _make_vehicle_dict(
            id=3, brand="Citroën", model="Berlingo", variant="Trim Mid", power_hp=120, price_try=1_750_000
        ),
        _make_vehicle_dict(
            id=4, brand="Renault", model="Megane", variant="Sedan", power_hp=140, price_try=1_900_000
        ),
        _make_vehicle_dict(
            id=5, brand="Toyota", model="Corolla", variant="Hybrid", fuel_type="hybrid", power_hp=140, price_try=2_000_000
        ),
    ]
    res = generate_recommendations(Preference(budget_max_try=2_500_000), vehicles=pool)
    assert isinstance(res, RecommendationResult)
    assert res.total_matches == 5
    assert len(res.all_matches) == 5
    assert all(m.cost_per_100km_try is not None and m.cost_per_100km_try > 0 for m in res.all_matches)

    berlingo_in_top = [r for r in res.recommendations if r.brand == "Citroën" and r.model == "Berlingo"]
    assert len(berlingo_in_top) == 1
    assert berlingo_in_top[0].variant == "Trim Best"
    assert [r.rank for r in res.recommendations] == [1, 2, 3]
