"""Tests for the static compare page and its i18n keys (T45)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app

STATIC_DIR = Path(__file__).resolve().parents[1] / "app" / "static"
COMPARE_HTML = STATIC_DIR / "compare.html"
COMPARE_JS = STATIC_DIR / "js" / "compare.js"
I18N_DIR = STATIC_DIR / "i18n"
CHARTJS_CDN = "https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("AI_PROVIDER", "none")
    get_settings.cache_clear()
    yield TestClient(create_app())
    get_settings.cache_clear()


def _load_i18n(lang: str) -> dict:
    return json.loads((I18N_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def _resolve_key(data: dict, dotted_key: str) -> object:
    current: object = data
    for part in dotted_key.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _flatten_keys(data: dict, prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for key, value in data.items():
        full = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            keys.update(_flatten_keys(value, full))
        else:
            keys.add(full)
    return keys


def test_compare_page_is_served(client: TestClient) -> None:
    response = client.get("/compare.html")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


@pytest.mark.parametrize("lang", ["tr", "en"])
def test_compare_html_i18n_keys_exist(lang: str) -> None:
    html = COMPARE_HTML.read_text(encoding="utf-8")
    translations = _load_i18n(lang)
    keys = re.findall(r'data-i18n(?:-[a-z-]+)?="([^"]+)"', html)
    assert keys
    missing = [key for key in keys if not isinstance(_resolve_key(translations, key), str)]
    assert not missing, f"Missing in {lang}.json: {missing}"


def test_compare_i18n_key_sets_match_across_languages() -> None:
    tr_compare = _load_i18n("tr")["compare"]
    en_compare = _load_i18n("en")["compare"]
    tr_keys = _flatten_keys(tr_compare)
    en_keys = _flatten_keys(en_compare)
    assert tr_keys
    assert tr_keys == en_keys


@pytest.mark.parametrize("lang", ["tr", "en"])
def test_compare_js_i18n_keys_exist(lang: str) -> None:
    js = COMPARE_JS.read_text(encoding="utf-8")
    translations = _load_i18n(lang)
    keys = [k for k in re.findall(r'"(compare\.[A-Za-z0-9.]+)"', js) if not k.endswith(".")]
    assert keys
    missing = [key for key in keys if not isinstance(_resolve_key(translations, key), str)]
    assert not missing, f"Missing in {lang}.json: {missing}"


def test_chartjs_cdn_loaded_before_compare_js() -> None:
    html = COMPARE_HTML.read_text(encoding="utf-8")
    chart_pos = html.find(CHARTJS_CDN)
    script_pos = html.find('src="js/compare.js"')
    assert chart_pos != -1
    assert script_pos != -1
    assert chart_pos < script_pos
