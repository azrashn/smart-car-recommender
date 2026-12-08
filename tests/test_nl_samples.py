"""Format checks and rule-parser accuracy for the natural-language sample set (T16)."""

from __future__ import annotations

import json
import re

import pytest

from app.preferences.rule_parser import parse_preferences_text
from app.schemas.preference import PreferenceDraft, ScoringPriorities
from tests.nl_samples import SAMPLES_PATH, evaluate, load_nl_samples

SAMPLES = load_nl_samples()
DRAFT_FIELDS = set(PreferenceDraft.model_fields)
PRIORITY_FIELDS = set(ScoringPriorities.model_fields)


def test_thirty_samples_split_20_tr_10_en():
    assert len(SAMPLES) == 30
    assert len(load_nl_samples("tr")) == 20
    assert len(load_nl_samples("en")) == 10


def test_ids_are_unique_and_match_language():
    ids = [s["id"] for s in SAMPLES]
    assert len(set(ids)) == len(ids)
    for sample in SAMPLES:
        assert re.fullmatch(rf"{sample['language']}-\d{{2}}", sample["id"])


def test_sample_keys_and_types():
    for sample in SAMPLES:
        assert set(sample) == {"id", "language", "text", "expected"}, sample["id"]
        assert sample["language"] in {"tr", "en"}
        assert isinstance(sample["text"], str) and sample["text"].strip()
        assert isinstance(sample["expected"], dict)


def test_texts_are_unique():
    texts = [s["text"] for s in SAMPLES]
    assert len(set(texts)) == len(texts)


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["id"] for s in SAMPLES])
def test_expected_keys_are_draft_fields_and_values_pass_schema(sample):
    expected = sample["expected"]
    assert set(expected) <= DRAFT_FIELDS
    assert "language" not in expected  # language is the request's, not an extraction target
    assert set(expected.get("priorities", {})) <= PRIORITY_FIELDS
    PreferenceDraft.model_validate(expected)  # raises on bad enum / range / min > max


def test_file_is_utf8_json_list():
    data = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, list)


# ---------------------------------------------------------------------------
# Rule parser accuracy (field level)
# ---------------------------------------------------------------------------
# Thresholds leave room for one or two fields of drift. Known misses (spelled-out
# and slang budgets) are listed in docs/nl-samples.md; raise the thresholds when
# the parser improves.

MIN_ACCURACY_ALL = 0.92
MIN_ACCURACY_TR = 0.90
MIN_ACCURACY_EN = 0.88


def _rule_report():
    return evaluate(SAMPLES, lambda text: parse_preferences_text(text).preference)


def test_rule_parser_accuracy_on_nl_samples():
    report = _rule_report()
    summary = report.summary()
    print("\n" + summary)  # visible with `pytest -s`; also part of any failure message
    assert report.accuracy() >= MIN_ACCURACY_ALL, summary
    assert report.accuracy("tr") >= MIN_ACCURACY_TR, summary
    assert report.accuracy("en") >= MIN_ACCURACY_EN, summary


def test_rule_parser_never_returns_wrong_budget_silently():
    # A missed budget must stay empty (reported as missing), never become a wrong number.
    for result in _rule_report().wrong():
        if result.field.startswith("budget_"):
            assert result.actual is None, result
