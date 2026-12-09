"""Tests for T06: catalogue page (catalog.html + catalog.js) and its TR/EN strings."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import STATIC_DIR
from app.main import create_app

I18N_KEY = re.compile(r'data-i18n(?:-placeholder|-aria-label)?="(catalog\.[^"]+)"')
JS_I18N_KEY = re.compile(r'"(catalog\.[A-Za-z.]+)"')


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app())


def _flatten(data: dict, prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for key, value in data.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            keys |= _flatten(value, path)
        else:
            keys.add(path)
    return keys


def _i18n_keys(language: str) -> set[str]:
    data = json.loads((STATIC_DIR / "i18n" / f"{language}.json").read_text(encoding="utf-8"))
    return {key for key in _flatten(data) if key.startswith("catalog.")}


def _used_keys() -> set[str]:
    html = (STATIC_DIR / "catalog.html").read_text(encoding="utf-8")
    js = (STATIC_DIR / "js" / "catalog.js").read_text(encoding="utf-8")
    return set(I18N_KEY.findall(html)) | set(JS_I18N_KEY.findall(js))


@pytest.mark.parametrize(
    ("path", "content_type"),
    [
        ("/catalog.html", "text/html"),
        ("/js/catalog.js", "javascript"),
        ("/css/catalog.css", "text/css"),
    ],
)
def test_catalog_assets_are_served(client: TestClient, path: str, content_type: str) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert content_type in response.headers["content-type"]


def test_catalog_page_has_list_filters_and_detail(client: TestClient) -> None:
    html = client.get("/catalog.html").text

    for element_id in ("filterForm", "catalogList", "catalogPager", "vehicleDialog"):
        assert f'id="{element_id}"' in html
    for name in ("brand", "fuel_type", "body_type", "transmission", "min_price", "max_price"):
        assert f'name="{name}"' in html
    assert 'src="js/nav.js"' in html
    assert 'src="js/catalog.js"' in html


def test_catalog_page_loads_i18n_before_nav(client: TestClient) -> None:
    html = client.get("/catalog.html").text

    i18n = html.index('src="js/i18n.js"')
    assert i18n < html.index('src="js/nav.js"') < html.index('src="js/catalog.js"')
    assert client.get("/js/i18n.js").status_code == 200


def test_catalog_script_redraws_on_language_change() -> None:
    js = (STATIC_DIR / "js" / "catalog.js").read_text(encoding="utf-8")

    assert '"automatch:languagechange"' in js


def test_filter_options_match_api_enums() -> None:
    html = (STATIC_DIR / "catalog.html").read_text(encoding="utf-8")

    for value in ("petrol", "diesel", "hybrid", "electric"):
        assert f'<option value="{value}"' in html
    for value in ("hatchback", "sedan", "suv", "wagon", "mpv"):
        assert f'<option value="{value}"' in html
    for value in ("manual", "automatic"):
        assert f'<option value="{value}"' in html


def test_catalog_script_uses_catalog_api() -> None:
    js = (STATIC_DIR / "js" / "catalog.js").read_text(encoding="utf-8")

    assert '"/api/vehicles"' in js
    assert "price_checked_at" in js
    assert "spec_source_url" in js
    assert "price_source_url" in js
    # API text must never be injected as HTML.
    assert "innerHTML" not in js


@pytest.mark.parametrize("language", ["tr", "en"])
def test_every_used_key_exists_in_translations(language: str) -> None:
    missing = _used_keys() - _i18n_keys(language)

    assert not missing, f"missing in {language}.json: {sorted(missing)}"


def test_tr_and_en_have_the_same_catalog_keys() -> None:
    assert _i18n_keys("tr") == _i18n_keys("en")


def test_nav_links_to_catalog_page() -> None:
    nav = Path(STATIC_DIR / "js" / "nav.js").read_text(encoding="utf-8")

    assert '"catalog.html"' in nav
