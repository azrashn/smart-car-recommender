"""Tests for the T36 ablation script. No real AI requests are made."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from app.ai import reset_provider
from app.ai.cache import get_default_cache

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ablation.py"


@pytest.fixture
def ablation(monkeypatch):
    for name in ("AI_PROVIDER", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AI_PROVIDER", "none")
    reset_provider()
    spec = importlib.util.spec_from_file_location("ablation", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "ablation", module)  # dataclasses need it
    spec.loader.exec_module(module)
    yield module
    reset_provider()
    get_default_cache().clear()


class FakeProvider:
    name = "fake"
    model = "fake-model"
    is_available = True

    def __init__(self, reply):
        self.reply = json.dumps(reply)
        self.calls = 0

    def generate(self, prompt, *, system_instruction=None, json_output=False):
        self.calls += 1
        return self.reply


def test_without_ai_only_the_rule_parser_is_reported(ablation, capsys, tmp_path):
    out = tmp_path / "report.md"
    assert ablation.main(["--output", str(out)]) == 0
    report = out.read_text(encoding="utf-8")
    assert "AI was **not run**" in report
    assert "| rule | 100/102" in report
    assert "| ai |" not in report
    assert report in capsys.readouterr().out


def test_rejected_ai_answers_fall_back_to_rule_parser(ablation, monkeypatch):
    provider = FakeProvider("not a JSON object")
    monkeypatch.setattr(ablation, "get_provider", lambda: provider)
    samples = ablation.load_nl_samples()
    ai, combined = ablation.run_ai(samples, delay=0)
    assert provider.calls == len(samples)  # one request per sample, no cache hits
    assert ai.fallbacks == combined.fallbacks == len(samples)
    assert ai.valid_rate == 0
    rule = ablation.run_rule(samples)
    assert combined.report.accuracy() == rule.report.accuracy()


def test_valid_ai_answers_are_scored(ablation, monkeypatch):
    provider = FakeProvider({"transmission": "automatic"})
    monkeypatch.setattr(ablation, "get_provider", lambda: provider)
    ai, combined = ablation.run_ai(ablation.load_nl_samples("en")[:2], delay=0)
    assert ai.fallbacks == combined.fallbacks == 0
    assert all(d.transmission == "automatic" for d in ai.drafts.values())


def test_combined_run_applies_the_text_rules_like_the_endpoint(ablation, monkeypatch):
    # The model ignores the rejected body type; the endpoint corrects it in code.
    provider = FakeProvider({"body_types": []})
    monkeypatch.setattr(ablation, "get_provider", lambda: provider)
    sample = {"id": "x", "language": "tr", "text": "SUV olmasın, 2 milyon", "expected": {}}
    ai, combined = ablation.run_ai([sample], delay=0)
    assert ai.drafts[sample["text"]].body_types == []
    assert "suv" not in combined.drafts[sample["text"]].body_types
    assert len(combined.drafts[sample["text"]].body_types) == 4
