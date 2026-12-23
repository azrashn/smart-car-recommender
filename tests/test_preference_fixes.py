"""M2 fixes from the test report: one section per item."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import STATIC_DIR
from app.main import app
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
        ("güvenli bir şey pahalı istemiyorum", "safety"),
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


# ---------------------------------------------------------------------------
# 3. "sadece / yalnızca" and new keywords
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "key"),
    [("sadece hızlı olsun", "performance"), ("yalnızca yakıt az yaksın", "fuel_economy")],
)
def test_only_one_criterion_matters(text, key):
    priorities = parsed(text)["priorities"]
    assert priorities.pop(key) == "high"
    assert set(priorities.values()) == {"none"}


def test_only_keeps_every_named_criterion():
    priorities = parsed("sadece hızlı ve güvenli olsun")["priorities"]
    assert priorities["performance"] == priorities["safety"] == "high"
    assert priorities["budget_fit"] == "none"


@pytest.mark.parametrize(
    "text",
    ["sadece benzinli", "sadece otomatik", "sadece ucuz değil güvenli de olsun"],
)
def test_only_before_a_filter_keeps_priorities(text):
    assert "none" not in parsed(text)["priorities"].values()


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("sportif gözükmesi önemli", "performance"),
        ("sporty bir araç", "performance"),
        ("seri bir araba", "performance"),
        ("motor gücü önemli", "performance"),
        ("güçlü motor", "performance"),
        ("beygir yüksek olsun", "performance"),
        ("yakıtı az olsun", "fuel_economy"),
        ("az yakan", "fuel_economy"),
        ("yakıt önemli", "fuel_economy"),
    ],
)
def test_new_keywords(text, key):
    assert parsed(text)["priorities"][key] == "high"


def test_serisi_is_not_a_performance_word():
    assert parsed("BMW 3 serisi")["priorities"]["performance"] == "medium"


def test_only_and_missed_keywords_are_applied_to_an_ai_result():
    ai = TextExtractionResult(preference=PreferenceDraft(), method="ai")
    assert apply_text_rules("sadece hızlı olsun", ai).preference.priorities.weights() == {
        "fuel_economy": 0,
        "interior_space": 0,
        "performance": 3,
        "budget_fit": 0,
        "safety": 0,
    }
    assert apply_text_rules("sportif olsun", ai).preference.priorities.performance.value == "high"
    low = TextExtractionResult(
        preference=PreferenceDraft(priorities={"performance": "low"}), method="ai"
    )
    assert apply_text_rules("sportif olsun", low).preference.priorities.performance.value == "low"


# ---------------------------------------------------------------------------
# 4. Budget reading
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "low", "high"),
    [
        ("3 milyon 500 bin", None, 3_500_000),
        ("3 milyon ama 500 bin daha çıkabilirim", None, 3_500_000),
        ("bütçem 3 milyon, 500 bin daha verebilirim", None, 3_500_000),
        ("en az 2 en fazla 3 milyon", 2_000_000, 3_000_000),
        ("üç buçuk milyon", None, 3_500_000),
        ("iki milyon", None, 2_000_000),
        ("beş yüz bin", None, 500_000),
        ("yarım milyon", None, 500_000),
        ("3 milyon ama 500 bin daha çıkamam", None, 3_000_000),
        ("bir araba, 2 milyon", None, 2_000_000),
    ],
)
def test_budget_reading(text, low, high):
    result = parsed(text)
    assert (result["budget_min_try"], result["budget_max_try"]) == (low, high)


def test_composed_budget_is_filled_into_an_ai_result():
    ai = TextExtractionResult(
        preference=PreferenceDraft(), missing_fields=["budget_max_try"], method="ai"
    )
    result = apply_text_rules("3 milyon ama 500 bin daha çıkabilirim", ai)
    assert result.preference.budget_max_try == 3_500_000
    assert result.missing_fields == []


def test_plain_budget_from_ai_is_kept():
    ai = TextExtractionResult(preference=PreferenceDraft(budget_max_try=2_000_000), method="ai")
    assert apply_text_rules("2 milyon civarı", ai).preference.budget_max_try == 2_000_000


# ---------------------------------------------------------------------------
# 5. No budget limit
# ---------------------------------------------------------------------------

client = TestClient(app)


@pytest.mark.parametrize(
    "text",
    ["bütçe sınırım yok", "bütçem sınırsız", "sınırsız bütçe", "no budget limit"],
)
def test_no_budget_limit_is_read(text):
    result = parse_preferences_text(text)
    assert result.preference.budget_unlimited is True
    assert result.preference.budget_max_try is None
    assert result.missing_fields == []


@pytest.mark.parametrize("text", ["2 milyon, fiyat önemsiz", "otomatik bir araç"])
def test_budget_is_not_unlimited_by_default(text):
    assert parsed(text)["budget_unlimited"] is False


def test_preference_needs_a_budget_unless_unlimited():
    with pytest.raises(ValidationError):
        Preference()
    pref = Preference(budget_unlimited=True, budget_max_try=1_000_000)
    assert pref.budget_max_try is None
    assert pref.hard_filter_criteria()["budget_max"] is None


def test_unlimited_budget_reaches_recommendations_without_a_budget_filter():
    body = {"budget_unlimited": True}
    assert client.post("/api/preferences/form", json=body).status_code == 200
    data = client.post("/api/recommendations", json=body).json()
    assert data["status"] == "success"
    assert "budget_max" not in data["applied_filters"]


def test_unlimited_budget_is_not_asked_again():
    data = client.post("/api/preferences/text", json={"text": "bütçe sınırım yok"}).json()
    assert data["missing_fields"] == []
    assert "budget_max_try" not in [q["field"] for q in data["follow_up_questions"]]


# ---------------------------------------------------------------------------
# 6. The free-text card lists all five priorities
# ---------------------------------------------------------------------------


def test_free_text_card_shows_every_priority():
    script = (Path(STATIC_DIR) / "js" / "survey.js").read_text(encoding="utf-8")
    card = script[script.index("function renderFtCard") : script.index("// --- follow-up")]
    assert 'level !== "medium"' not in card
    assert '(d.priorities || {})[field] || "medium"' in card
    for field in ScoringPriorities.model_fields:
        assert f"{field}:" in card


# ---------------------------------------------------------------------------
# Wider "not important / not wanted" vocabulary
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "phrase",
    [
        "önemli değil", "önemsiz", "önemsemiyoruz", "önemi yok", "önem vermiyorum",
        "önemli bulmuyorum", "mühim değil", "öncelik değil", "umurumda değil",
        "takmıyorum", "beni ilgilendirmiyor", "derdim değil", "peşinde değilim",
        "boşver", "fark etmiyor", "sorun değil", "sorun olmaz", "dert değil",
        "gerekli değil", "gerekmiyor", "lazım değil", "ihtiyacım yok", "beklentim yok",
        "olmasa da idare eder", "istemiyoruz", "aramıyorum", "beklemiyorum",
        "düşünmüyorum", "sevmiyorum", "hoşlanmıyorum", "tercih etmiyorum",
    ],
)  # fmt: skip
def test_indifference_wordings(phrase):
    assert parsed(f"güvenlik {phrase}")["priorities"]["safety"] == "none"


@pytest.mark.parametrize(
    "text",
    [
        "safety is not necessary", "safety is not that important", "I don't need safety",
        "not interested in safety", "safety is no big deal",
    ],
)  # fmt: skip
def test_english_indifference_wordings(text):
    assert parsed(text)["priorities"]["safety"] == "none"


@pytest.mark.parametrize(
    "text",
    [
        "güvenli olmayan araba almam",
        "güvenlik olmazsa olmaz",
        "güvenli olmazsa almam",
        "güvenlik olmadan olmaz",
        "güvenlikten vazgeçmem",
        "I don't want to compromise on safety",
    ],
)
def test_wordings_that_still_ask_for_the_criterion(text):
    assert parsed(text)["priorities"]["safety"] == "high"


@pytest.mark.parametrize(
    "text",
    [
        "dizel olmaz", "dizel sevmiyorum", "dizel tercih etmiyorum", "dizel düşünmüyorum",
        "dizel almam", "I don't want diesel", "I don't like diesel",
    ],
)  # fmt: skip
def test_rejection_wordings_filter_the_fuel(text):
    assert parsed(text)["fuel_types"] == ["petrol", "hybrid", "electric"]


def test_must_have_is_not_a_rejection():
    assert parsed("otomatik olmazsa olmaz")["transmission"] == "automatic"
    assert parsed("dizel de sorun değil")["fuel_types"] == []


# ---------------------------------------------------------------------------
# "orta / ortalama" stays medium, "küçük olsa da olur" is low
# ---------------------------------------------------------------------------

MIDDLE_AND_LOW = [
    ("performans orta olsun", "performance", "medium"),
    ("güvenliği ortalama olsa da yeterli", "safety", "medium"),
    ("bagaj küçük olsa da olur", "interior_space", "low"),
    ("ortalama bir güvenlik yeter", "safety", "medium"),
    ("orta seviyede performans", "performance", "medium"),
    ("bagaj hacmi normal olsun", "interior_space", "medium"),
    ("performans düşük olsa da olur", "performance", "low"),
    ("küçük bir bagaj da olur", "interior_space", "low"),
]


@pytest.mark.parametrize(("text", "key", "level"), MIDDLE_AND_LOW)
def test_middle_and_low_wordings(text, key, level):
    assert parsed(text)["priorities"][key] == level


@pytest.mark.parametrize(("text", "key", "level"), MIDDLE_AND_LOW)
def test_text_rules_do_not_raise_an_ai_answer(text, key, level):
    for guess in (level, "high"):
        ai = TextExtractionResult(
            preference=PreferenceDraft(priorities={key: guess}), method="ai"
        )
        priorities = apply_text_rules(text, ai).preference.priorities
        assert getattr(priorities, key).value == level


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("güvenli orta boy bir araç", "safety"),
        ("orta segment hızlı bir araba", "performance"),
        ("bagaj küçük olmasın", "interior_space"),
        ("küçük bagaj istemiyorum", "interior_space"),
    ],
)
def test_size_words_do_not_lower_a_priority(text, key):
    assert parsed(text)["priorities"][key] == "high"


# ---------------------------------------------------------------------------
# Colloquial sentences from the second test round
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "budget"),
    [("üç milyonum var", 3_000_000), ("2 buçuk milyonum var", 2_500_000),
     ("2,5 milyonum var", 2_500_000), ("3.5 mn bütçe", 3_500_000)],
)  # fmt: skip
def test_colloquial_budget(text, budget):
    assert parsed(text)["budget_max_try"] == budget


def test_unread_amount_does_not_erase_the_ai_budget():
    ai = TextExtractionResult(preference=PreferenceDraft(budget_max_try=3_000_000), method="ai")
    text = "üç milyoncuk var"  # spelled amount the parser cannot read
    assert apply_text_rules(text, ai).preference.budget_max_try == 3_000_000


@pytest.mark.parametrize(
    ("text", "key", "level"),
    [
        ("performance can be average", "performance", "medium"),
        ("bagajı çok büyük olmasa da olur", "interior_space", "low"),
        ("çok büyük bagaj gerekmiyor", "interior_space", "low"),
        ("çok hızlı olmasına gerek yok", "performance", "low"),
        ("çok hızlı olmasın", "performance", "low"),
        ("hızlı olmasın", "performance", "low"),
        ("güçte benim için önemli", "performance", "high"),
        ("çekişi iyi olsun", "performance", "high"),
        ("big boot", "interior_space", "high"),
        ("bagaj küçük olmasın", "interior_space", "high"),
        ("güvenlik çok önemli değil", "safety", "none"),
        ("alım gücü düşük", "performance", "medium"),
    ],
)
def test_colloquial_priorities(text, key, level):
    assert parsed(text)["priorities"][key] == level
    ai = TextExtractionResult(preference=PreferenceDraft(priorities={key: level}), method="ai")
    assert getattr(apply_text_rules(text, ai).preference.priorities, key).value == level


def test_fed_up_with_manual_means_automatic():
    assert parsed("manuelden bıktım")["transmission"] == "automatic"


@pytest.mark.parametrize(
    ("text", "fuels"),
    [
        ("eski arabam dizeldi, artık benzinli istiyorum", ["petrol"]),
        ("eski arabam dizeldi artık benzinli istiyorum", ["petrol"]),
        ("eski arabam dizel, benzinli olsun", ["petrol"]),
        ("eski arabam yerine dizel istiyorum", ["diesel"]),
        ("hibriti düşünüyorum", ["hybrid"]),
    ],
)
def test_the_old_car_is_not_a_wish(text, fuels):
    assert parsed(text)["fuel_types"] == fuels
