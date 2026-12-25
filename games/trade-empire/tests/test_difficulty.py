"""AN-17: Easy adds a tip; Hard is the existing Blackout mode, kept in step with its switch."""
import sys
import types

from .pagefiles import page_text


def _choose(level):
    sys.modules["js"].window = types.SimpleNamespace(NoyvjDifficulty=types.SimpleNamespace(get=lambda slug: level))


def test_only_easy_shows_the_tip(game_env):
    tip = game_env.elements["easy-tip"]
    panels = sys.modules["trade_panels_fleet"]
    for level, shown in (("normal", False), ("easy", True), ("hard", False)):
        _choose(level)
        panels.render_needs_strip()
        assert tip.hidden is not shown
        assert tip.innerText.startswith("Tip:") is shown


def test_a_dark_run_under_way_locks_the_choice(game_env):
    blackout, state = sys.modules["trade_blackout"], sys.modules["trade_runstate"]
    assert blackout.blackout_lock_reason() == ""
    assert blackout.set_blackout(True)
    assert blackout.blackout_lock_reason() == ""
    state.total_sales_count = 1
    assert "Dark Run" in blackout.blackout_lock_reason()


def test_wired_on_both_pages():
    for page in ("index.html", "pc.html"):
        html = page_text(page)
        assert 'id="difficulty-slot"' in html and "shared/difficulty.js" in html and 'id="easy-tip"' in html


def test_hard_and_blackout_move_together_on_the_live_page(base):
    from playwright.sync_api import sync_playwright

    from browser_helpers import open_game

    pressed = "document.getElementById('blackout-toggle-button').getAttribute('aria-pressed')"
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("NoyvjDifficulty.set('trade-empire', 'hard')")
        assert page.evaluate(pressed) == "true"
        page.evaluate("NoyvjDifficulty.set('trade-empire', 'easy')")
        assert page.evaluate(pressed) == "false"
        page.wait_for_function("document.getElementById('easy-tip').textContent.startsWith('Tip:')")
        page.evaluate("window.pyodide.runPython('set_blackout(True)\\nrender()')")
        page.wait_for_function("NoyvjDifficulty.get('trade-empire') === 'hard'")
        assert page.errors == []
        browser.close()
