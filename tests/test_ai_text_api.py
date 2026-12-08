"""Tests for POST /api/preferences/text (M4, T32). No real Gemini requests are made."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

import app.ai.extraction as extraction
from app.ai import LLMProviderError, reset_provider
from app.ai.cache import ResponseCache, get_default_cache
from app.ai.extraction import extract_text_preferences
from app.main import create_app

URL = "/api/preferences/text"


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    for name in ("AI_PROVIDER", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    reset_provider()
    get_default_cache().clear()
    yield
    reset_provider()
    get_default_cache().clear()


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


class FakeProvider:
    name = "fake"

    def __init__(self, reply="{}", error=None):
        self.reply = reply if isinstance(reply, str) else json.dumps(reply)
        self.error = error
        self.calls = 0

    @property
    def is_available(self):
        return True

    def generate(self, prompt, *, system_instruction=None, json_output=False):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.reply


def use_provider(monkeypatch, provider):
    """Make the endpoint use ``provider`` instead of the configured one."""
    monkeypatch.setattr(extraction, "get_provider", lambda: provider)


TR_TEXT = "Şehir içinde kullanacağım, otomatik vites olsun, bütçem 1,5 milyon TL."


# --- AI off (default): M2 rule parser ----------------------------------------


def test_ai_off_uses_rule_parser(client):
    response = client.post(URL, json={"text": TR_TEXT, "language": "tr"})
    assert response.status_code == 200
    body = response.json()
    assert body["method"] == "rule"
    assert body["preference"]["budget_max_try"] == 1_500_000
    assert body["preference"]["transmission"] == "automatic"
    assert body["preference"]["language"] == "tr"
    assert body["missing_fields"] == []


def test_missing_budget_is_reported(client):
    response = client.post(URL, json={"text": "Otomatik vites bir SUV istiyorum."})
    assert response.status_code == 200
    body = response.json()
    assert body["preference"]["budget_max_try"] is None
    assert body["missing_fields"] == ["budget_max_try"]


def test_request_language_wins_over_detection(client):
    english = "I need an automatic SUV, budget 1.5 million"
    detected = client.post(URL, json={"text": english}).json()
    forced = client.post(URL, json={"text": english, "language": "tr"}).json()
    assert detected["preference"]["language"] == "en"
    assert forced["preference"]["language"] == "tr"


# --- AI on (fake provider) ---------------------------------------------------


def test_ai_result_is_used_when_valid(client, monkeypatch):
    provider = FakeProvider({"budget_max_try": 1500000, "transmission": "automatic"})
    use_provider(monkeypatch, provider)
    body = client.post(URL, json={"text": TR_TEXT, "language": "tr"}).json()
    assert body["method"] == "ai"
    assert body["preference"]["budget_max_try"] == 1_500_000
    assert provider.calls == 1


@pytest.mark.parametrize(
    "provider",
    [
        FakeProvider("not json"),
        FakeProvider({"budget_max_try": 1500000, "colour": "red"}),
        FakeProvider(error=LLMProviderError("timeout")),
    ],
)
def test_ai_problems_fall_back_to_rule_parser(client, monkeypatch, provider):
    use_provider(monkeypatch, provider)
    response = client.post(URL, json={"text": TR_TEXT})
    assert response.status_code == 200  # never 503 (api-contract R2)
    body = response.json()
    assert body["method"] == "rule"
    assert body["preference"]["budget_max_try"] == 1_500_000


# --- Input validation ---------------------------------------------------------


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"text": ""},
        {"text": "a" * 2001},
        {"text": "araba", "language": "de"},
        {"text": "araba", "extra": True},
        {"text": 123},
    ],
)
def test_invalid_requests_return_422(client, payload):
    assert client.post(URL, json=payload).status_code == 422


def test_text_at_contract_limit_is_accepted(client):
    assert client.post(URL, json={"text": "a" * 2000}).status_code == 200


def test_form_endpoint_still_works(client):
    response = client.post("/api/preferences/form", json={"budget_max_try": 1_000_000})
    assert response.status_code == 200


# --- Function level -----------------------------------------------------------


def test_extract_text_preferences_without_ai_matches_rule_parser():
    from app.preferences.rule_parser import parse_preferences_text

    result = extract_text_preferences(TR_TEXT, "tr")
    expected = parse_preferences_text(TR_TEXT)
    assert result.method == "rule"
    assert result.preference.model_dump(exclude={"language"}) == expected.preference.model_dump(
        exclude={"language"}
    )
    assert result.missing_fields == expected.missing_fields


def test_extract_text_preferences_uses_given_cache():
    provider = FakeProvider({"budget_max_try": 1500000})
    cache = ResponseCache()
    first = extract_text_preferences(TR_TEXT, "tr", provider, cache)
    second = extract_text_preferences(TR_TEXT, "tr", provider, cache)
    assert first == second and first.method == "ai"
    assert provider.calls == 1
