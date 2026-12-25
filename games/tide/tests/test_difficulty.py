"""AN-17: the difficulty choice only adds a tip (Easy) or leaves out previews (Hard)."""
import types
import sys

from .pagefiles import game_css, page_text


def _choose(level):
    sys.modules["js"].window = types.SimpleNamespace(NoyvjDifficulty=types.SimpleNamespace(get=lambda slug: level))


def test_easy_adds_a_tip_and_hard_drops_the_forecast(game_env):
    m = game_env.module
    tip, line = game_env.elements["easy-tip"], game_env.elements["forecast-line"]
    for level, tipped, forecast in (("normal", False, True), ("easy", True, True), ("hard", False, False)):
        _choose(level)
        before = m.state.funds
        m.render()
        assert tip.hidden is not tipped and line.hidden is not forecast
        assert tip.innerText.startswith("Tip:") is tipped
        assert m.state.funds == before


def test_wired_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html and 'id="easy-tip"' in html
    assert 'html[data-tide-difficulty="hard"] .afford-panel' in game_css()


def test_changing_the_choice_redraws_the_live_page(base):
    from playwright.sync_api import sync_playwright

    from browser_helpers import open_game

    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("NoyvjDifficulty.set('tide', 'easy')")
        assert page.locator("#easy-tip").is_visible()
        page.evaluate("NoyvjDifficulty.set('tide', 'hard')")
        assert page.locator("#forecast-line").is_hidden() and page.locator("#easy-tip").is_hidden()
        assert not page.page_errors
        browser.close()
