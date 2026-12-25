"""The harbour panels in the real page: an opened panel stays open, and keeps focus, when a button redraws it."""

import pytest
from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_an_open_panel_survives_a_redraw_with_focus(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 800)
        page.click("#harbour-group-puzzles > summary")  # LZ-4: opening the group is what fetches the puzzles
        page.wait_for_function("document.querySelector('#hb-acid-body .acid-board')", timeout=60000)
        page.click("#hb-acid > summary")
        page.focus("#hb-acid-tap-5")
        page.keyboard.press("Enter")
        page.wait_for_function("document.querySelector('#hb-acid-body').textContent.includes('Taps: 1')"
                               " || document.querySelector('#hb-acid-body').textContent.includes('Balanced in 1')")
        assert page.evaluate("document.getElementById('hb-acid').open")
        assert page.evaluate("document.activeElement.id") == "hb-acid-tap-5"
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert not page.page_errors
        browser.close()
