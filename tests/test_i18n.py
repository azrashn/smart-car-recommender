"""Tests for T15: tr/en key parity and HTML key coverage."""

from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path

import pytest

from app.config import STATIC_DIR

I18N_DIR = Path(STATIC_DIR) / "i18n"
LANGUAGES = ("tr", "en")

# TODO(T15 phase B): survey.html has no i18n keys yet. Remove this exception
# when survey.html is migrated to survey.* keys.
EXCLUDED_PAGES = {"survey.html"}


def _load(lang: str) -> dict:
    return json.loads((I18N_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def _flatten(node: dict, prefix: str = "") -> dict[str, object]:
    """Flatten nested dicts into {"a.b.c": leaf_value}."""
    leaves: dict[str, object] = {}
    for name, value in node.items():
        path = f"{prefix}.{name}" if prefix else name
        if isinstance(value, dict):
            leaves.update(_flatten(value, path))
        else:
            leaves[path] = value
    return leaves


class _KeyCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.keys: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            if not value:
                continue
            if name == "data-i18n":
                self.keys.add(value.strip())
            elif name.startswith("data-i18n-") and name not in {
                "data-i18n-attr",
                "data-i18n-params",
            }:
                # data-i18n-<attribute>="key" shorthand (placeholder, aria-label, title, ...)
                self.keys.add(value.strip())
            elif name == "data-i18n-attr":
                for pair in value.split(";"):
                    _, _, key = pair.partition(":")
                    if key.strip():
                        self.keys.add(key.strip())


def _html_pages() -> list[Path]:
    return sorted(p for p in Path(STATIC_DIR).rglob("*.html") if p.name not in EXCLUDED_PAGES)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_json_files_are_valid_objects(lang: str) -> None:
    assert isinstance(_load(lang), dict)


def test_tr_and_en_have_identical_keys() -> None:
    tr_keys = set(_flatten(_load("tr")))
    en_keys = set(_flatten(_load("en")))

    assert sorted(tr_keys - en_keys) == [], "keys only in tr.json"
    assert sorted(en_keys - tr_keys) == [], "keys only in en.json"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_values_are_non_empty_strings(lang: str) -> None:
    bad = [
        key
        for key, value in _flatten(_load(lang)).items()
        if not isinstance(value, str) or not value.strip()
    ]

    assert bad == []


def test_html_pages_are_found() -> None:
    assert {p.name for p in _html_pages()} >= {"index.html", "results.html", "scenario.html"}


@pytest.mark.parametrize("page", _html_pages(), ids=lambda p: p.name)
def test_html_keys_exist_in_tr_json(page: Path) -> None:
    collector = _KeyCollector()
    collector.feed(page.read_text(encoding="utf-8"))
    known = set(_flatten(_load("tr")))

    assert sorted(collector.keys - known) == []


def test_key_collector_reads_all_attribute_forms() -> None:
    collector = _KeyCollector()
    collector.feed(
        '<input data-i18n-placeholder="a.b" data-i18n-aria-label="c.d" '
        'data-i18n-attr="title:e.f;alt:g.h" data-i18n-params=\'{"x":1}\'>'
        '<p data-i18n="i.j"></p>'
    )

    assert collector.keys == {"a.b", "c.d", "e.f", "g.h", "i.j"}
