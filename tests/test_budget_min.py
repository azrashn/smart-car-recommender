"""The minimum budget is a hard filter: cars priced below it are not recommended."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.engine.filters import (
    apply_hard_filters,
    evaluate_hard_filters,
    filter_by_budget_min,
)
from app.main import app
from app.schemas.preference import Preference

CARS = [
    {"id": 1, "price_try": 900_000},
    {"id": 2, "price_try": 1_500_000},
    {"id": 3, "price_try": 3_000_000},
    {"id": 4, "price_try": None},
    {"id": 5, "price_try": "abc"},
]


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(app)


def test_filter_keeps_cars_at_or_above_the_minimum() -> None:
    kept = [v["id"] for v in filter_by_budget_min(CARS, 1_500_000)]
    assert kept == [2, 3]  # the minimum itself is allowed; no price or a bad price is dropped


@pytest.mark.parametrize("minimum", [None, 0, -5])
def test_filter_is_off_without_a_positive_minimum(minimum) -> None:
    assert len(filter_by_budget_min(CARS, minimum)) == len(CARS)


def test_range_applies_both_ends_and_is_counted_separately() -> None:
    criteria = {"budget_max": 2_000_000, "budget_min": 1_000_000}
    assert [v["id"] for v in apply_hard_filters(CARS, criteria)] == [2]
    _, eliminated = evaluate_hard_filters(CARS, criteria)
    assert eliminated["budget_min"] == 3  # 900k, no price, bad price


def test_preference_sends_the_minimum_to_the_filters() -> None:
    pref = Preference(budget_max_try=5_000_000, budget_min_try=3_000_000)
    assert pref.hard_filter_criteria()["budget_min"] == 3_000_000
    assert Preference(budget_max_try=5_000_000).hard_filter_criteria()["budget_min"] is None


def test_recommendations_respect_the_minimum(client: TestClient) -> None:
    body = client.post(
        "/api/recommendations",
        json={"budget_max_try": 5_000_000, "budget_min_try": 3_000_000},
    ).json()
    assert body["status"] == "success"
    prices = [m["price_try"] for m in body["all_matches"]]
    assert prices and min(prices) >= 3_000_000 and max(prices) <= 5_000_000
    assert all(r["price_try"] >= 3_000_000 for r in body["recommendations"])
    assert body["applied_filters"]["budget_min"] == 3_000_000


def test_luxury_range_no_longer_returns_a_cheap_car(client: TestClient) -> None:
    body = client.post(
        "/api/recommendations",
        json={"budget_max_try": 12_000_000, "budget_min_try": 8_000_000},
    ).json()
    if body["status"] == "success":
        assert min(r["price_try"] for r in body["recommendations"]) >= 8_000_000
    else:
        assert "budget_min" in body["conflicting_constraints"]


@pytest.mark.parametrize("language", ["tr", "en"])
def test_minimum_above_every_price_gives_a_conflict_with_a_suggestion(
    client: TestClient, language: str
) -> None:
    body = client.post(
        "/api/recommendations",
        json={"budget_max_try": 50_000_000, "budget_min_try": 49_000_000, "language": language},
    ).json()
    assert body["status"] == "conflict"
    assert body["conflicting_constraints"] == ["budget_min"]
    suggestion = next(s for s in body["suggestions"] if s["constraint"] == "budget_min")
    assert suggestion["current_value"] == 49_000_000
    assert suggestion["suggested_value"] < 49_000_000
    assert suggestion["additional_matches_unlocked"] >= 1
    assert "TL" in suggestion["message"]


def test_minimum_zero_or_missing_changes_nothing(client: TestClient) -> None:
    base = client.post("/api/recommendations", json={"budget_max_try": 3_000_000}).json()
    zero = client.post(
        "/api/recommendations", json={"budget_max_try": 3_000_000, "budget_min_try": 0}
    ).json()
    assert base["total_matches"] == zero["total_matches"]
