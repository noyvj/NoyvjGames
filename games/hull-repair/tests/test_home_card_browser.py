"""R4-HRMO-7: the phone's home card shows the rooms restored out of the whole station and the current deck."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_card_counts_restored_rooms_and_names_the_deck(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        assert page.is_visible("#home-progress")
        assert page.inner_text("#hp-text") == "Rooms restored: 0 of 44 · Deck: Docking Ring"
        page.evaluate("window.pyodide.runPython('game.draw.load_answer(game.board.solution); game._record()')")
        page.evaluate("window.hullRepairRefresh()")
        assert page.inner_text("#hp-text") == "Rooms restored: 1 of 44 · Deck: Docking Ring"
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        browser.close()
        browser, page = open_game(p, base)
        assert page.is_hidden("#home-progress")
        browser.close()
