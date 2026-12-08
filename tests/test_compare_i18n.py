from pathlib import Path

STATIC = Path(__file__).resolve().parents[1] / "app" / "static"


def test_compare_page_loads_i18n_before_nav():
    html = (STATIC / "compare.html").read_text(encoding="utf-8")
    assert html.index('src="js/i18n.js"') < html.index('src="js/nav.js"')


def test_compare_script_redraws_on_language_change():
    script = (STATIC / "js" / "compare.js").read_text(encoding="utf-8")
    assert "automatch:languagechange" in script
