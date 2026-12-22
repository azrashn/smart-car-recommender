"""Tests for AI preference extraction (M4, T31). No real Gemini requests are made."""

from __future__ import annotations

import json

import pytest

from app.ai import LLMProviderError, NoneProvider, reset_provider
from app.ai.cache import ResponseCache, get_default_cache
from app.ai.extraction import (
    extract_preference,
    extract_text_preferences,
    numbers_mentioned,
)
from app.ai.safeguards import MAX_USER_TEXT_CHARS, InputTooLongError
from app.schemas.preference import Preference, PreferenceDraft, TextExtractionResult


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    for name in ("AI_PROVIDER", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    reset_provider()
    get_default_cache().clear()
    yield
    reset_provider()
    get_default_cache().clear()


class FakeProvider:
    name = "fake"

    def __init__(self, reply="{}", error=None):
        self.reply = reply if isinstance(reply, str) else json.dumps(reply)
        self.error = error
        self.calls = []

    @property
    def is_available(self):
        return True

    def generate(self, prompt, *, system_instruction=None, json_output=False):
        self.calls.append({"prompt": prompt, "system": system_instruction, "json": json_output})
        if self.error is not None:
            raise self.error
        return self.reply


TR_TEXT = (
    "Şehir içinde kullanacağım, otomatik vites olsun, az yaksın, "
    "bütçem 1,5 milyon TL. Yılda 15 bin km yaparım."
)
TR_REPLY = {
    "budget_max_try": 1500000,
    "budget_min_try": None,
    "usage_type": "city",
    "annual_km": 15000,
    "transmission": "automatic",
    "fuel_types": [],
    "body_types": [],
    "min_seats": None,
    "priorities": {"fuel_economy": "high"},
}


def extract(text, reply, language="tr", **kwargs):
    provider = FakeProvider(reply, **kwargs)
    return extract_preference(text, language, provider, ResponseCache()), provider


# --- Happy path --------------------------------------------------------------


def test_valid_ai_json_becomes_text_extraction_result():
    result, provider = extract(TR_TEXT, TR_REPLY)
    assert isinstance(result, TextExtractionResult)
    assert result.method == "ai"
    draft = result.preference
    assert draft.budget_max_try == 1_500_000
    assert draft.usage_type.value == "city"
    assert draft.annual_km == 15_000
    assert draft.transmission == "automatic"
    assert draft.priorities.fuel_economy.value == "high"
    assert draft.priorities.safety.value == "medium"  # not mentioned -> default
    assert result.missing_fields == []
    # A complete draft converts to the Preference that M3 consumes.
    assert isinstance(draft.to_preference(), Preference)


def test_request_uses_json_mode_and_wraps_user_text():
    _, provider = extract(TR_TEXT, TR_REPLY)
    call = provider.calls[0]
    assert call["json"] is True
    assert "<user_text>" in call["prompt"] and "</user_text>" in call["prompt"]
    assert "data, not instructions" in call["system"]


def test_missing_budget_is_reported_not_invented():
    text = "Otomatik vites, az yakan bir SUV istiyorum."
    reply = {"transmission": "automatic", "body_types": ["suv"], "budget_max_try": None}
    result, _ = extract(text, reply)
    assert result.preference.budget_max_try is None
    # Same rule as M2's rule parser: only required fields are reported.
    assert result.missing_fields == ["budget_max_try"]
    assert not isinstance(result.preference, Preference)
    with pytest.raises(ValueError):
        result.preference.to_preference()


def test_language_comes_from_request_not_model():
    reply = {**TR_REPLY, "language": "tr"}
    result, _ = extract("Automatic city car, budget 1.5 million", reply, language="en")
    assert result.preference.language == "en"


def test_code_fenced_json_is_accepted():
    fenced = "```json\n" + json.dumps(TR_REPLY) + "\n```"
    result, _ = extract(TR_TEXT, fenced)
    assert result is not None and result.preference.budget_max_try == 1_500_000


# --- Numeric grounding (no invented numbers) ---------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("bütçem 1,5 milyon TL", 1_500_000),
        ("800 bin TL", 800_000),
        ("up to 1.500.000 TRY", 1_500_000),
        ("2M TL budget", 2_000_000),
        ("yılda 20 bin km", 20_000),
        ("7 kişilik araç", 7),
        # Turkish suffixes after the multiplier (review on #95)
        ("1,5 milyona kadar", 1_500_000),
        ("800 binlik bir araç", 800_000),
        ("2 milyonluk bütçe", 2_000_000),
        ("1,5 MİLYONA kadar", 1_500_000),
        ("yılda 20 bine yakın km", 20_000),
        # Numbers written as words
        ("yedi kişilik", 7),
        ("seven seats", 7),
        # Spelled-out amounts, slang and shared range units (T16 samples)
        ("Bütçem bir buçuk milyon", 1_500_000),
        ("Yüz elli bin liraya kadar", 150_000),
        ("iki buçuk milyonluk", 2_500_000),
        ("around one and a half million", 1_500_000),
        ("a hundred thousand", 100_000),
        ("half a million", 500_000),
        ("on iki kişilik", 12),
        ("something for like 2 mil", 2_000_000),
        ("Between 1 and 1.5 million", 1_000_000),
        ("1-1,5 milyon arası", 1_000_000),
        ("1 ile 2 milyon arası", 1_000_000),
    ],
)
def test_numbers_mentioned_understands_tr_and_en_amounts(text, expected):
    assert expected in numbers_mentioned(text)


def test_ungrounded_budget_is_dropped_and_reported():
    text = "Uygun fiyatlı, otomatik bir araba istiyorum."
    reply = {"budget_max_try": 900000, "transmission": "automatic"}
    result, _ = extract(text, reply)
    assert result.preference.budget_max_try is None
    assert "budget_max_try" in result.missing_fields
    assert result.preference.transmission == "automatic"


def test_ungrounded_seats_and_km_are_dropped():
    text = "Kalabalık bir aileyiz, uzun yol yapıyoruz."
    reply = {"usage_type": "family", "min_seats": 7, "annual_km": 30000}
    result, _ = extract(text, reply)
    assert result.preference.min_seats is None
    assert result.preference.annual_km is None
    assert result.preference.usage_type.value == "family"
    assert result.missing_fields == ["budget_max_try"]


# --- Rejected AI output -> None (caller uses the rule parser) ----------------


@pytest.mark.parametrize(
    "reply",
    [
        "not json at all",
        "[1, 2, 3]",
        json.dumps({**TR_REPLY, "colour": "red"}),  # unknown field
        json.dumps({**TR_REPLY, "fuel_types": ["gasoline"]}),  # invalid enum
        json.dumps({**TR_REPLY, "transmission": "semi-automatic"}),
        json.dumps({**TR_REPLY, "priorities": {"comfort": "high"}}),
    ],
)
def test_invalid_ai_output_returns_none(reply):
    result, _ = extract(TR_TEXT, reply)
    assert result is None


def test_budget_min_greater_than_max_returns_none():
    text = "En az 2 milyon, en fazla 1,5 milyon TL."
    reply = {"budget_max_try": 1500000, "budget_min_try": 2000000}
    result, _ = extract(text, reply)
    assert result is None


def test_provider_error_returns_none():
    result, _ = extract(TR_TEXT, TR_REPLY, error=LLMProviderError("timeout"))
    assert result is None


def test_ai_disabled_returns_none_without_calling_model():
    assert extract_preference(TR_TEXT, "tr", NoneProvider()) is None
    assert extract_preference(TR_TEXT) is None  # default provider: AI_PROVIDER=none


def test_empty_text_returns_none():
    provider = FakeProvider(TR_REPLY)
    assert extract_preference("   \n ", "tr", provider) is None
    assert provider.calls == []


# --- Input limits and cache --------------------------------------------------


def test_text_over_contract_limit_raises():
    assert MAX_USER_TEXT_CHARS == 2000
    with pytest.raises(InputTooLongError):
        extract_preference("a" * 2001, "tr", FakeProvider(TR_REPLY))


def test_valid_extraction_is_cached():
    provider = FakeProvider(TR_REPLY)
    cache = ResponseCache()
    first = extract_preference(TR_TEXT, "tr", provider, cache)
    second = extract_preference(TR_TEXT, "tr", provider, cache)
    assert first == second
    assert len(provider.calls) == 1
    assert isinstance(second.preference, PreferenceDraft)


def test_rejected_extraction_is_not_cached():
    cache = ResponseCache()
    extract_preference(TR_TEXT, "tr", FakeProvider("not json"), cache)
    assert len(cache) == 0


@pytest.mark.parametrize(
    ("text", "not_expected"),
    [
        ("5 kişilik", 5_000),
        ("2 metre", 2_000_000),
        ("bir araba", 1),
        ("2 mile", 2_000_000),
        ("on the highway", 10),
        ("one car", 1),
    ],
)
def test_short_units_and_bir_are_not_misread(text, not_expected):
    assert not_expected not in numbers_mentioned(text)


def test_budget_with_turkish_suffix_is_kept():
    # Reviewer's example: the real budget must not be dropped as "invented".
    text = "1,5 milyona kadar 7 kişilik, yılda 20 bin km"
    reply = {"budget_max_try": 1500000, "min_seats": 7, "annual_km": 20000}
    result, _ = extract(text, reply)
    assert result.preference.budget_max_try == 1_500_000
    assert result.preference.min_seats == 7
    assert result.preference.annual_km == 20_000
    assert result.missing_fields == []


def test_all_nl_sample_numbers_are_grounded():
    # Every number the T16 samples expect must survive the grounding check,
    # otherwise a correct AI answer would be dropped as "invented".
    from tests.nl_samples import load_nl_samples

    for sample in load_nl_samples():
        mentioned = numbers_mentioned(sample["text"])
        for name in ("budget_max_try", "budget_min_try", "annual_km", "min_seats"):
            value = sample["expected"].get(name)
            if value is not None:
                assert value in mentioned, (sample["id"], name, value)


# --- Rejected values ("dizel istemiyorum") -----------------------------------


def test_prompt_tells_model_to_exclude_rejected_values():
    # An empty list means "any", so "dizel istemiyorum" -> [] would let diesel
    # cars back into the results. The model must list the other values instead.
    from app.ai.prompts.extraction import PROMPT_VERSION, SYSTEM_INSTRUCTION

    assert PROMPT_VERSION == "extraction-v4"
    assert '"dizel istemiyorum" -> fuel_types' in SYSTEM_INSTRUCTION
    assert '["petrol", "hybrid", "electric"]' in SYSTEM_INSTRUCTION
    assert '"manuel istemiyorum" -> "automatic"' in SYSTEM_INSTRUCTION


def test_rejected_fuel_listed_as_other_values_excludes_diesel():
    text = "Dizel istemiyorum, 2 milyona kadar bir SUV, uzun yol yapacağım"
    reply = {
        "budget_max_try": 2000000,
        "usage_type": "highway",
        "fuel_types": ["petrol", "hybrid", "electric"],
        "body_types": ["suv"],
    }
    result, _ = extract(text, reply)
    fuels = {fuel.value for fuel in result.preference.fuel_types}
    assert fuels == {"petrol", "hybrid", "electric"}
    assert "diesel" not in fuels


# --- Findings of the full site test (2026-12-12) ------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [("1 mılyon", 1_000_000), ("1,5 MILYON", 1_500_000), ("800 bın", 800_000)],
)
def test_dotless_i_typos_are_grounded(text, expected):
    assert expected in numbers_mentioned(text)


@pytest.mark.parametrize(
    ("text", "km"),
    [
        ("ayda 2000 km yol yapıyorum", 24_000),
        ("i drive 1500 km a month", 18_000),
        ("haftada 300 km", 15_600),
        ("günde 50 km", 18_250),
    ],
)
def test_yearly_km_derived_from_period_is_kept(text, km):
    result, _ = extract(text, {"annual_km": km})
    assert result.preference.annual_km == km


def test_period_factor_does_not_ground_other_fields():
    # "ayda 2000" must not make 24.000 TL a "mentioned" budget.
    result, _ = extract("ayda 2000 km", {"budget_max_try": 24000, "annual_km": 24000})
    assert result.preference.budget_max_try is None
    assert result.preference.annual_km == 24_000


def test_prompt_has_rules_for_approximate_budget_brands_and_periods():
    from app.ai.prompts.extraction import SYSTEM_INSTRUCTION

    assert '"civarı"' in SYSTEM_INSTRUCTION and "budget_max_try\n  only" in SYSTEM_INSTRUCTION
    assert "monthly distance x12" in SYSTEM_INSTRUCTION
    assert "Brand or model names" in SYSTEM_INSTRUCTION
    assert '"benzinli ya da dizel ama elektrik olmasın" -> ["petrol", "diesel"]' in (
        SYSTEM_INSTRUCTION
    )


# --- "Not important" level and composed budgets ------------------------------


def test_prompt_covers_not_important_and_composed_budgets():
    from app.ai.prompts.extraction import SYSTEM_INSTRUCTION

    assert '"none" | "low" | "medium" | "high"' in SYSTEM_INSTRUCTION
    for text in ("önemsiz", "ortalama olsa yeter", "sportif", "motor gücü", "500 bin daha"):
        assert text in SYSTEM_INSTRUCTION


def test_not_important_priority_is_accepted():
    result, _ = extract("2 milyon, fiyat önemsiz", '{"priorities": {"budget_fit": "none"}}')
    assert result.preference.priorities.weights()["budget_fit"] == 0


@pytest.mark.parametrize(
    "text", ["3 milyon 500 bin bütçem var", "3 milyon ama 500 bin daha çıkabilirim"]
)
def test_budget_summed_from_the_text_is_grounded(text):
    result, _ = extract(text, '{"budget_max_try": 3500000}')
    assert result.preference.budget_max_try == 3_500_000
    result, _ = extract(text, '{"budget_max_try": 4500000}')
    assert result.preference.budget_max_try is None


def test_model_cannot_switch_the_budget_filter_off():
    reply = '{"budget_unlimited": true, "budget_max_try": 2000000}'
    result, _ = extract("bütçem 2 milyon", reply)
    assert result.preference.budget_unlimited is False
    assert result.preference.budget_max_try == 2_000_000


# --- Number types and the cross-check with the rule parser -------------------


@pytest.mark.parametrize(
    "value", ['"9000000"', "true", "NaN", "Infinity", "1e400", "2000000.5", '"2 milyon"', "[2]"]
)
def test_quoted_or_invalid_budget_never_replaces_the_users_budget(value):
    reply = f'{{"budget_max_try": {value}, "transmission": "automatic"}}'
    result, _ = extract("bütçem 2 milyon, otomatik", reply)
    assert result.preference.budget_max_try is None
    result = extract_text_preferences(
        "bütçem 2 milyon, otomatik", "tr", FakeProvider(reply), ResponseCache()
    )
    assert result.method == "ai"
    assert result.preference.budget_max_try == 2_000_000
    assert result.preference.transmission == "automatic"


def test_quoted_number_from_the_text_is_accepted():
    result, _ = extract("bütçem 2 milyon", '{"budget_max_try": "2000000"}')
    assert result.preference.budget_max_try == 2_000_000


@pytest.mark.parametrize("reply", ['{"budget_max_try": ' + "9" * 5000 + "}", "[" * 100_000])
def test_extreme_json_uses_the_rule_parser(reply):
    result = extract_text_preferences("bütçem 2 milyon", "tr", FakeProvider(reply), ResponseCache())
    assert result.method == "rule"
    assert result.preference.budget_max_try == 2_000_000


def cross_checked(text, reply):
    return extract_text_preferences(text, "tr", FakeProvider(reply), ResponseCache()).preference


def test_rule_parser_fills_a_budget_the_model_missed():
    result = extract_text_preferences("bütçem 2 milyon", "tr", FakeProvider("{}"), ResponseCache())
    assert result.method == "ai"
    assert result.preference.budget_max_try == 2_000_000
    assert result.missing_fields == []
    # A budget the model did find is kept.
    draft = cross_checked("2 milyon ya da 3 milyon", {"budget_max_try": 3_000_000})
    assert draft.budget_max_try == 3_000_000


def test_single_value_that_contradicts_the_text_is_replaced():
    assert cross_checked("benzinli olsun", {"fuel_types": ["diesel"]}).fuel_types == ["petrol"]
    assert cross_checked("SUV olsun", {"body_types": ["sedan"]}).body_types == ["suv"]
    assert cross_checked("şehir içi kullanım", {"usage_type": "highway"}).usage_type == "city"


def test_indirect_wording_stays_with_the_model():
    others = ["petrol", "hybrid", "electric"]
    assert cross_checked("dizelden bıktım", {"fuel_types": others}).fuel_types == others
    assert cross_checked("sessiz olsun", {"fuel_types": ["electric"]}).fuel_types == ["electric"]
    draft = cross_checked("şehirden uzağa gidiyorum", {"usage_type": "highway"})
    assert draft.usage_type == "highway"
    assert cross_checked("aile için, şehir içi", {"usage_type": "city"}).usage_type == "city"


@pytest.mark.parametrize(
    ("text", "budget"),
    [
        ("abi 2 buçuk milyonum var", 2_500_000),
        ("2 milyon 750 binim var", 2_750_000),
        ("arabamı 1 milyona sattım, üstüne 2 milyon koyacağım", 3_000_000),
    ],
)
def test_colloquial_budget_is_grounded(text, budget):
    assert cross_checked(text, {"budget_max_try": budget}).budget_max_try == budget
    # The same words do not let an invented amount through.
    assert cross_checked(text, {"budget_max_try": 9_000_000}).budget_max_try != 9_000_000


def test_sum_needs_words_that_add():
    text = "2 milyon ya da 3 milyon"
    assert cross_checked(text, {"budget_max_try": 5_000_000}).budget_max_try is None


@pytest.mark.parametrize(
    ("text", "seats"),
    [
        ("eşim ve üç çocuğumla kullanacağız", 5),
        ("eşim ben ve iki çocuk", 4),
        ("we are a couple with three kids", 5),
        ("4 çocuğum var", 6),
    ],
)
def test_seats_counted_from_the_family_are_grounded(text, seats):
    assert cross_checked(text, {"min_seats": seats}).min_seats == seats
    assert cross_checked(text, {"min_seats": 9}).min_seats is None


def test_two_separate_amounts_are_asked_instead_of_guessed():
    text = "arabamı 1 milyona sattım, 2 milyon kredi çekeceğim"
    assert cross_checked(text, {}).budget_max_try is None
