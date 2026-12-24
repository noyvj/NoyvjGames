"""AN-17: the difficulty choice only adds a tip (Easy) or leaves out the efficiency lines (Hard)."""
import sys
import types

from .pagefiles import game_css, page_text


def _choose(level):
    sys.modules["js"].window = types.SimpleNamespace(NoyvjDifficulty=types.SimpleNamespace(get=lambda slug: level))


def test_only_easy_shows_the_tip_and_it_never_tags_the_chain(game_env):
    tip = game_env.elements["easy-tip"]
    for level, shown in (("normal", False), ("easy", True), ("hard", False)):
        _choose(level)
        game_env.module.render()
        assert tip.hidden is not shown
        assert ("new material" in tip.innerText) is shown
    assert game_env.chain.assist_used is False


def test_wired_on_both_pages_and_hard_hides_the_lines():
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html and 'id="easy-tip"' in html
    assert 'html[data-loop-difficulty="hard"] .invest-stats' in game_css()


def test_changing_the_choice_redraws_the_live_page(base):
    from playwright.sync_api import sync_playwright

    from browser_helpers import open_game

    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.locator("#easy-tip").is_hidden()
        page.evaluate("NoyvjDifficulty.set('loop', 'easy')")
        assert page.locator("#easy-tip").is_visible()
        page.evaluate("NoyvjDifficulty.set('loop', 'hard')")
        assert page.locator("#repair-stats").is_hidden() and page.locator("#easy-tip").is_hidden()
        assert not page.page_errors
        browser.close()
