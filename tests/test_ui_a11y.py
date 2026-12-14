"""Tests for T48: page-level accessibility basics of the static pages."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from app.config import STATIC_DIR

PAGES = sorted(Path(STATIC_DIR).glob("*.html"))


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_page_has_one_h1_and_main_landmark(page: Path) -> None:
    html = page.read_text(encoding="utf-8")
    assert len(re.findall(r"<h1[\s>]", html)) == 1, "exactly one h1 per page"
    assert re.search(r"<main[\s>]", html), "page needs a <main> landmark"
    assert 'lang="' in html.split(">", 3)[1] + html[:200]


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.name)
def test_progressbar_has_its_own_accessible_name(page: Path) -> None:
    html = page.read_text(encoding="utf-8")
    for tag in re.findall(r"<[^>]*role=\"progressbar\"[^>]*>", html):
        assert "aria-label" in tag or "aria-labelledby" in tag


def test_nav_adds_skip_link_with_translated_label() -> None:
    nav = (Path(STATIC_DIR) / "js" / "nav.js").read_text(encoding="utf-8")
    assert "skip-link" in nav and "nav.skipToContent" in nav


def test_decorative_skeleton_cards_are_hidden_from_screen_readers() -> None:
    html = (Path(STATIC_DIR) / "results.html").read_text(encoding="utf-8")
    cards = re.findall(r"<div[^>]*skeleton-card[^>]*>", html)
    assert cards and all('aria-hidden="true"' in card for card in cards)


def test_scenario_error_offers_retry_without_raw_error_text() -> None:
    import json

    for lang in ("tr", "en"):
        data = json.loads((Path(STATIC_DIR) / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        error = data["scenario"]["error"]
        assert "{message}" not in error["unreachable"]
        assert error["retry"]


def test_survey_budget_hint_shows_catalogue_range_in_both_languages() -> None:
    """Low budgets (e.g. 800.000 TL) cannot match any car; the survey says so up front."""
    import json

    html = (Path(STATIC_DIR) / "survey.html").read_text(encoding="utf-8")
    assert 'id="budgetRangeHint"' in html
    for lang in ("tr", "en"):
        data = json.loads((Path(STATIC_DIR) / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        budget = data["survey"]["budget_max"]
        assert "{min}" in budget["range"] and "{max}" in budget["range"]
        assert "{min}" in budget["tooLow"]


def test_conflict_constraint_names_are_translated_not_raw() -> None:
    """Karya's manual test (AI B3): the blocking-constraints list showed raw names."""
    import json

    js = (Path(STATIC_DIR) / "js" / "results.js").read_text(encoding="utf-8")
    keys = set(re.findall(r'\["(\w+)", "[^"]+"\]', js.split("CONSTRAINT_LABELS")[1].split("};")[0]))
    assert {"budgetMax", "transmission", "fuelTypes", "bodyTypes", "seatsMin"} <= keys
    for lang in ("tr", "en"):
        names = json.loads((Path(STATIC_DIR) / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        names = names["results"]["conflict"]["constraintNames"]
        assert keys <= set(names)
        assert all("_" not in value for value in names.values())
