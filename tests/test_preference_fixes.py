"""M2 fixes from the test report: one section per item."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import STATIC_DIR
from app.preferences.rule_parser import apply_text_rules, parse_preferences_text
from app.schemas.preference import (
    Preference,
    PreferenceDraft,
    Priority,
    ScoringPriorities,
    TextExtractionResult,
    priority_weight,
)

# ---------------------------------------------------------------------------
# 1. "Not important" priority (weight 0)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("level", "weight"), [("none", 0), ("low", 1), ("medium", 2), ("high", 3)]
)
def test_priority_weights(level, weight):
    assert priority_weight(Priority(level)) == weight


def test_none_priority_is_accepted_and_old_values_still_work():
    pref = Preference(
        budget_max_try=1_000_000,
        priorities={"safety": "none", "performance": "high", "budget_fit": "low"},
    )
    assert pref.priorities.weights() == {
        "fuel_economy": 2,
        "interior_space": 2,
        "performance": 3,
        "budget_fit": 1,
        "safety": 0,
    }


def test_survey_offers_not_important_for_every_criterion():
    html = (Path(STATIC_DIR) / "survey.html").read_text(encoding="utf-8")
    assert html.count('data-value="none"') == len(ScoringPriorities.model_fields)


# ---------------------------------------------------------------------------
# 2. Negative sentences
# ---------------------------------------------------------------------------


def parsed(text: str) -> dict:
    return parse_preferences_text(text).preference.model_dump(mode="json")


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("hızlı araba istemiyorum", "performance"),
        ("güvenli olmasa da olur", "safety"),
        ("ucuz olmasına gerek yok", "budget_fit"),
        ("güvenliği hiç önemsemiyorum", "safety"),
        ("fiyat önemsiz", "budget_fit"),
        ("geniş olmasına gerek yok", "interior_space"),
        ("performans umurumda değil", "performance"),
        ("yakıt önemli değil", "fuel_economy"),
    ],
)
def test_ruled_out_priority_is_none(text, key):
    priorities = parsed(text)["priorities"]
    assert priorities.pop(key) == "none"
    assert set(priorities.values()) == {"medium"}


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("güvenlikten ödün vermek istemiyorum", "safety"),
        ("küçük bagaj istemiyorum", "interior_space"),
        ("güvenli araba olsun dizel istemiyorum", "safety"),
        ("güvenli olsun hızlı araba istemiyorum", "safety"),
    ],
)
def test_negation_about_something_else_keeps_priority_high(text, key):
    assert parsed(text)["priorities"][key] == "high"


@pytest.mark.parametrize(
    ("text", "field", "expected"),
    [
        ("dizel kesinlikle olmasın", "fuel_types", ["petrol", "hybrid", "electric"]),
        ("elektrikli olmasın", "fuel_types", ["petrol", "diesel", "hybrid"]),
        ("SUV istemiyorum", "body_types", ["hatchback", "sedan", "wagon", "mpv"]),
        ("dizel olmasın, benzinli olsun", "fuel_types", ["petrol"]),
        ("dizel olmasa da olur", "fuel_types", []),
        ("otomatik şart değil", "transmission", None),
        ("otomatik olmasına gerek yok", "transmission", None),
    ],
)
def test_rejected_and_optional_filters(text, field, expected):
    assert parsed(text)[field] == expected


def test_text_rules_override_an_ai_result():
    ai = TextExtractionResult(
        preference=PreferenceDraft(
            transmission="automatic",
            fuel_types=["diesel"],
            priorities={"safety": "high", "fuel_economy": "high"},
        ),
        method="ai",
    )
    text = "güvenliği hiç önemsemiyorum, otomatik şart değil, dizel olmasın, az yaksın"
    pref = apply_text_rules(text, ai).preference
    assert pref.priorities.safety.value == "none"
    assert pref.priorities.fuel_economy.value == "high"  # untouched
    assert pref.transmission is None
    assert [f.value for f in pref.fuel_types] == ["petrol", "hybrid", "electric"]


def test_text_rules_leave_an_ai_result_alone_without_explicit_statements():
    ai = TextExtractionResult(
        preference=PreferenceDraft(fuel_types=["diesel"], priorities={"safety": "low"}),
        method="ai",
    )
    assert apply_text_rules("çocuklarım için bir araç", ai).preference == ai.preference
