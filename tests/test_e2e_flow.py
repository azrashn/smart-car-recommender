"""End-to-end API flow (T55): survey -> recommendations -> compare -> scenario.

Every step uses the real application (``create_app``) and the production catalogue
``data/vehicles.csv``. The AI layer is switched off (``AI_PROVIDER=none``) so the
tests never need a network or an API key. Assertions check properties that hold for
any catalogue size (counts, ordering, consistency between steps), not fixed vehicle
names.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app

SURVEY_FORM = {
    "budget_max_try": 3_000_000,
    "transmission": "automatic",
    "min_seats": 5,
    "priorities": {"fuel_economy": "high", "budget_fit": "medium", "safety": "high"},
}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("AI_PROVIDER", "none")
    get_settings.cache_clear()
    yield TestClient(create_app())
    get_settings.cache_clear()


def _survey(client: TestClient) -> dict:
    response = client.post("/api/preferences/form", json=SURVEY_FORM)
    assert response.status_code == 200
    return response.json()


def test_full_flow_survey_to_scenario(client: TestClient) -> None:
    # 1. Survey: the form is validated and normalised.
    preference = _survey(client)
    assert preference["budget_max_try"] == SURVEY_FORM["budget_max_try"]

    # 2. Recommendations: the normalised preference goes in unchanged.
    rec = client.post("/api/recommendations", json=preference)
    assert rec.status_code == 200
    rec_body = rec.json()
    assert rec_body["status"] == "success"
    items = rec_body["recommendations"]
    assert 1 <= len(items) <= 5
    scores = [item["score"] for item in items]
    assert scores == sorted(scores, reverse=True)
    for item in items:
        assert item["price_try"] <= SURVEY_FORM["budget_max_try"]
        assert item["transmission"] == "automatic"
        assert item["explanation"]

    # 3. Compare: the top cars (2-3) from step 2 can be compared by ID.
    ids = [item["vehicle_id"] for item in items][:3]
    if len(ids) >= 2:
        cmp_response = client.get("/api/compare", params={"ids": ",".join(map(str, ids))})
        assert cmp_response.status_code == 200
        cmp_body = cmp_response.json()
        assert [v["id"] for v in cmp_body["vehicles"]] == ids
        assert all(v["seats"] >= 5 for v in cmp_body["vehicles"])
        assert cmp_body["assumptions"]["annual_km"] > 0

    # 4. Scenario with no overrides reproduces step 2 exactly.
    base = client.post("/api/scenarios", json={"preference": preference})
    assert base.status_code == 200
    base_items = base.json()["recommendations"]
    assert [i["vehicle_id"] for i in base_items] == [i["vehicle_id"] for i in items]
    assert all(i["rank_change"] == 0 for i in base_items)

    # 5. Scenario with a what-if: ranks are reported against the base run.
    what_if = client.post(
        "/api/scenarios",
        json={
            "preference": preference,
            "overrides": {
                "annual_km": 40_000,
                "priorities": {"performance": "high", "fuel_economy": "low"},
            },
        },
    )
    assert what_if.status_code == 200
    what_if_body = what_if.json()
    assert what_if_body["annual_km_used"] == 40_000
    base_rank = {i["vehicle_id"]: n for n, i in enumerate(items, start=1)}
    for n, item in enumerate(what_if_body["recommendations"], start=1):
        expected = base_rank.get(item["vehicle_id"])
        assert item["base_rank"] == expected
        assert item["rank_change"] == (None if expected is None else expected - n)


def test_flow_is_deterministic(client: TestClient) -> None:
    first = client.post("/api/recommendations", json=_survey(client)).json()
    second = client.post("/api/recommendations", json=_survey(client)).json()
    assert first == second


def test_flow_without_match_returns_conflict_report_in_both_endpoints(client: TestClient) -> None:
    impossible = {"budget_max_try": 50_000, "min_seats": 5}
    preference = client.post("/api/preferences/form", json=impossible).json()

    rec = client.post("/api/recommendations", json=preference)
    scenario = client.post("/api/scenarios", json={"preference": preference})

    assert rec.status_code == 200
    assert scenario.status_code == 200
    assert rec.json()["status"] == "conflict"
    assert scenario.json()["status"] == "conflict"
    assert rec.json()["suggestions"] == scenario.json()["suggestions"]


def test_invalid_survey_is_rejected_before_the_engine(client: TestClient) -> None:
    bad = client.post("/api/preferences/form", json={"budget_max_try": -1})
    assert bad.status_code == 422


def test_flow_does_not_need_ai(client: TestClient) -> None:
    assert client.get("/health").json()["ai_provider"] == "none"
    response = client.post("/api/recommendations", json=_survey(client))
    assert response.status_code == 200
    assert response.json()["recommendations"]


@pytest.mark.parametrize("page", ["/", "/survey.html", "/results.html", "/scenario.html"])
def test_frontend_pages_are_served(client: TestClient, page: str) -> None:
    response = client.get(page)
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
