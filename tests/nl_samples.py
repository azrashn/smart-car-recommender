"""Helpers for the natural-language sample set (T16), reused by the T36 ablation.

``tests/fixtures/nl_samples.json`` holds hand-written TR/EN sentences. Each
sample's ``expected`` dict lists ONLY the fields the sentence states explicitly;
a field that is absent from ``expected`` means "no expectation" and is not scored.

Typical use::

    from tests.nl_samples import evaluate, load_nl_samples

    report = evaluate(load_nl_samples(), lambda text: my_extractor(text))
    print(report.summary())

``predict`` is any ``text -> PreferenceDraft`` callable (rule parser, AI, ...).
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.schemas.preference import PreferenceDraft

SAMPLES_PATH = Path(__file__).parent / "fixtures" / "nl_samples.json"

# Fields compared as sets (order does not matter).
_SET_FIELDS = frozenset({"fuel_types", "body_types"})


def load_nl_samples(language: str | None = None) -> list[dict[str, Any]]:
    """Return the samples, optionally only those of ``language`` ("tr" or "en")."""
    samples = json.loads(SAMPLES_PATH.read_text(encoding="utf-8"))
    if language is not None:
        samples = [s for s in samples if s["language"] == language]
    return samples


@dataclass(frozen=True)
class FieldResult:
    sample_id: str
    language: str
    field: str  # "priorities.<criterion>" for priority sub-fields
    expected: Any
    actual: Any
    ok: bool


@dataclass
class Report:
    results: list[FieldResult] = field(default_factory=list)
    # (sample_id, field, actual) for fields with no expectation that the extractor filled in.
    unexpected: list[tuple[str, str, Any]] = field(default_factory=list)

    def accuracy(self, language: str | None = None) -> float:
        rows = [r for r in self.results if language in (None, r.language)]
        return sum(r.ok for r in rows) / len(rows) if rows else 0.0

    def wrong(self) -> list[FieldResult]:
        return [r for r in self.results if not r.ok]

    def per_field(self) -> dict[str, tuple[int, int]]:
        """``{field: (correct, total)}``."""
        counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for r in self.results:
            counts[r.field][0] += r.ok
            counts[r.field][1] += 1
        return {name: (c, t) for name, (c, t) in sorted(counts.items())}

    def summary(self) -> str:
        lines = []
        for label, lang in (("ALL", None), ("TR", "tr"), ("EN", "en")):
            rows = [r for r in self.results if lang in (None, r.language)]
            ok = sum(r.ok for r in rows)
            lines.append(f"{label}: {ok}/{len(rows)} fields correct ({self.accuracy(lang):.1%})")
        for name, (ok, total) in self.per_field().items():
            lines.append(f"  {name}: {ok}/{total}")
        for r in self.wrong():
            lines.append(
                f"WRONG {r.sample_id} {r.field}: expected {r.expected!r}, got {r.actual!r}"
            )
        for sample_id, name, actual in self.unexpected:
            lines.append(f"EXTRA {sample_id} {name}: {actual!r} (no expectation)")
        return "\n".join(lines)


def _normalize(name: str, value: Any) -> Any:
    return frozenset(value) if name in _SET_FIELDS else value


def _flatten(data: dict[str, Any]) -> dict[str, Any]:
    """Split ``priorities`` into ``priorities.<criterion>`` so each one is scored alone."""
    flat = {k: v for k, v in data.items() if k != "priorities"}
    for criterion, level in data.get("priorities", {}).items():
        flat[f"priorities.{criterion}"] = level
    return flat


def score_sample(sample: dict[str, Any], draft: PreferenceDraft) -> list[FieldResult]:
    """Compare ``draft`` with the sample's ``expected`` fields, one result per field."""
    actual = _flatten(draft.model_dump(mode="json"))
    results = []
    for name, expected in _flatten(sample["expected"]).items():
        got = actual.get(name)
        results.append(
            FieldResult(
                sample_id=sample["id"],
                language=sample["language"],
                field=name,
                expected=expected,
                actual=got,
                ok=_normalize(name, got) == _normalize(name, expected),
            )
        )
    return results


def _unexpected_fields(sample: dict[str, Any], draft: PreferenceDraft) -> list[tuple[str, Any]]:
    """Fields the extractor filled in although the sample states no expectation."""
    expected = _flatten(sample["expected"])
    defaults = _flatten(PreferenceDraft().model_dump(mode="json"))
    extras = []
    for name, value in _flatten(draft.model_dump(mode="json")).items():
        if name == "language" or name in expected:
            continue
        if value != defaults[name]:
            extras.append((name, value))
    return extras


def evaluate(samples: list[dict[str, Any]], predict: Callable[[str], PreferenceDraft]) -> Report:
    """Run ``predict`` on every sample and score the expected fields."""
    report = Report()
    for sample in samples:
        draft = predict(sample["text"])
        report.results.extend(score_sample(sample, draft))
        report.unexpected.extend(
            (sample["id"], name, value) for name, value in _unexpected_fields(sample, draft)
        )
    return report
