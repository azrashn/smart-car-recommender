"""Format checks for the natural-language sample set (T16)."""

from __future__ import annotations

import json
import re

import pytest

from app.schemas.preference import PreferenceDraft, ScoringPriorities
from tests.nl_samples import SAMPLES_PATH, load_nl_samples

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
