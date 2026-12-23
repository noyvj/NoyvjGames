"""I-11: wording and tone settings. terms.js is page code, so this checks the wiring (markup, script order, CSS, the
reset hook); tests/test_terms_browser.py drives the real page."""
import re
from pathlib import Path

from pagefiles import game_css

GAME_DIR = Path(__file__).resolve().parent.parent


def _html():
    return (GAME_DIR / "index.html").read_text(encoding="utf-8")


def test_the_settings_panel_has_a_wording_group_with_three_choices():
    html = _html()
    group = re.search(r'<div[^>]*id="vocab-group"[^>]*>(.*?)</div>', html, re.S).group(0)
    assert "data-no-terms" in group  # the buttons' own names must never be reworded
    assert re.findall(r'data-vocab="(\w+)"', group) == ["arrivals", "newcomers", "residents"]
    assert 'id="numbers-only-toggle-button"' in html


def test_terms_js_loads_after_settings_js_and_before_the_game_boots():
    html = _html()
    assert html.index('src="settings.js"') < html.index('src="terms.js"') < html.index('src="boot.js"')


def test_the_settings_panel_is_still_a_desktop_window_so_the_new_rows_travel_with_it():
    config = (GAME_DIR / "pc-config.json").read_text(encoding="utf-8")
    assert '["settings-panel", "settings-toggle-button", "Settings"]' in config


def test_numbers_only_hides_the_dot_stream_and_the_story_extras():
    css = game_css()
    rule = re.search(r"html\.numbers-only[^{]*\{[^}]*display: none", css).group(0)
    for selector in (".arrival-stream", "#thriving-vignette-box", "#story-chapters", "#news-ticker"):
        assert f"html.numbers-only {selector}" in css
    assert "display: none" in rule


def test_terms_js_stores_both_choices_per_browser_and_resets_with_settings():
    source = (GAME_DIR / "terms.js").read_text(encoding="utf-8")
    assert '"drift-vocabulary"' in source and '"drift-numbers-only"' in source
    assert "settings-reset-button" in source
    assert "localStorage" in source
    assert "setTimeout" not in source and "setInterval" not in source  # nothing timed


def test_the_changelog_mentions_the_wording_settings():
    text = (GAME_DIR / "changelog.json").read_text(encoding="utf-8")
    assert "wording and tone settings" in text
