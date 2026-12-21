import json
from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"
KEYS = (
    "needSurvey",
    "goToSurvey",
    "scoredCriteria",
    "cost100",
    "allMatches.title",
    "allMatches.note",
    "allMatches.inTop5",
    "sort.label",
    "sort.rank",
    "sort.price",
    "sort.cost100",
)


def _results(lang: str) -> dict:
    path = STATIC / "i18n" / f"{lang}.json"
    return json.loads(path.read_text(encoding="utf-8"))["results"]


def _get(data: dict, dotted: str):
    for part in dotted.split("."):
        data = data[part]
    return data


def test_results_markup_has_new_blocks():
    html = (STATIC / "results.html").read_text(encoding="utf-8")
    for element_id in ("resultsNeedSurvey", "allMatches", "allMatchesSort", "allMatchesList"):
        assert f'id="{element_id}"' in html


def test_sort_options_match_js_sorters():
    html = (STATIC / "results.html").read_text(encoding="utf-8")
    for value in ("rank", "price", "cost"):
        assert f'<option value="{value}"' in html


def test_results_i18n_keys_exist_in_both_languages():
    for lang in ("tr", "en"):
        data = _results(lang)
        for key in KEYS:
            assert _get(data, key).strip(), f"{lang}.json missing results.{key}"


def test_scored_criteria_text_has_both_placeholders():
    for lang in ("tr", "en"):
        text = _results(lang)["scoredCriteria"]
        assert "{scored}" in text and "{total}" in text
