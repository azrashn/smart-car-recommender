"""Tests for follow-up question suggestions (T14, FR-05)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.ai import reset_provider
from app.ai.cache import get_default_cache
from app.main import create_app
from app.preferences.follow_up import build_follow_up_questions, with_follow_up
from app.preferences.rule_parser import parse_preferences_text
from app.schemas.preference import (
    BodyType,
    FuelType,
    PreferenceDraft,
    UsageType,
)


@pytest.fixture(autouse=True)
def ai_off(monkeypatch):
    for name in ("AI_PROVIDER", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    reset_provider()
    get_default_cache().clear()
    yield
    reset_provider()
    get_default_cache().clear()


def _full_draft(**over) -> PreferenceDraft:
    data = {
        "budget_max_try": 1_000_000,
        "usage_type": "city",
        "transmission": "automatic",
        "fuel_types": ["petrol"],
        "body_types": ["suv"],
        "annual_km": 15_000,
    }
    data.update(over)
    return PreferenceDraft(**data)


def test_budgetless_turkish_text_asks_budget_first():
    result = parse_preferences_text("Şehir içinde otomatik bir SUV arıyorum.")
    qs = build_follow_up_questions(result.preference, "tr")
    assert qs[0].field == "budget_max_try"
    assert qs[0].input_type == "number"
    assert qs[0].question == qs[0].question_tr


def test_budgetless_english_text_asks_budget_first_in_english():
    result = parse_preferences_text("I want an automatic SUV for the city.")
    qs = build_follow_up_questions(result.preference, "en")
    assert qs[0].field == "budget_max_try"
    assert qs[0].question == qs[0].question_en
    assert qs[0].question_tr and qs[0].question_en


def test_fuel_question_texts():
    qs = build_follow_up_questions(_full_draft(fuel_types=[]), "en")
    assert [q.field for q in qs] == ["fuel_types"]
    assert qs[0].question == "Do you have a fuel type preference?"
    assert qs[0].question_tr == "Yakıt türü tercihiniz var mı?"
    assert qs[0].input_type == "multi_choice"


def test_everything_filled_gives_empty_list():
    assert build_follow_up_questions(_full_draft(), "tr") == []


def test_max_three_in_priority_order():
    qs = build_follow_up_questions(PreferenceDraft(), "tr")
    assert [q.field for q in qs] == ["budget_max_try", "usage_type", "transmission"]


def test_priority_skips_filled_fields():
    draft = _full_draft(usage_type=None, fuel_types=[], body_types=[], annual_km=None)
    qs = build_follow_up_questions(draft, "tr")
    assert [q.field for q in qs] == ["usage_type", "fuel_types", "body_types"]


def test_language_defaults_to_draft_language():
    qs = build_follow_up_questions(PreferenceDraft(language="en"))
    assert qs[0].question == qs[0].question_en


def test_option_values_match_enums():
    full = {}
    for draft in (
        PreferenceDraft(),
        _full_draft(budget_max_try=None, usage_type=None, transmission=None),
        _full_draft(fuel_types=[], body_types=[], annual_km=None),
    ):
        for q in build_follow_up_questions(draft, "tr"):
            full[q.field] = q
    expected = {
        "usage_type": {e.value for e in UsageType},
        "transmission": {"manual", "automatic"},
        "fuel_types": {e.value for e in FuelType},
        "body_types": {e.value for e in BodyType},
    }
    for field, values in expected.items():
        got = {o.value for o in full[field].options}
        assert "any" in got
        assert got - {"any"} == values
    assert full["budget_max_try"].options == []
    assert full["annual_km"].options == []


def test_wagon_label_matches_survey():
    draft = _full_draft(body_types=[])
    (q,) = build_follow_up_questions(draft, "tr")
    wagon = next(o for o in q.options if o.value == "wagon")
    assert wagon.label_tr == wagon.label_en == "Station Wagon"


def test_with_follow_up_idempotent_and_does_not_touch_missing_fields():
    result = parse_preferences_text("otomatik SUV")
    once = with_follow_up(result)
    twice = with_follow_up(once)
    assert once == twice
    assert once.follow_up_questions
    assert once.missing_fields == result.missing_fields == ["budget_max_try"]
    assert result.follow_up_questions == []


def test_with_follow_up_uses_result_language():
    result = parse_preferences_text("I want an automatic SUV, budget up to 2 million.")
    assert result.preference.language == "en"
    out = with_follow_up(result)
    assert out.follow_up_questions[0].question == out.follow_up_questions[0].question_en


def test_text_endpoint_returns_follow_up_questions_rule_path():
    client = TestClient(create_app())
    res = client.post(
        "/api/preferences/text",
        json={"text": "Şehir içinde otomatik bir SUV arıyorum.", "language": "tr"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["method"] == "rule"
    assert body["missing_fields"] == ["budget_max_try"]
    qs = body["follow_up_questions"]
    assert 1 <= len(qs) <= 3
    assert qs[0]["field"] == "budget_max_try"
