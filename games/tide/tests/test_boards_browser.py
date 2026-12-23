"""The harbour boards in the real page: plant a coral with the keyboard, cast the net, see the scene attributes."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_planting_a_coral_and_casting_the_net_in_the_real_page(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#output-invest-button').textContent !== 'Loading...'")
        assert page.get_attribute("#tide-scene", "data-sky") == "spring"
        assert page.locator("#tide-boats .tide-boat").count() == 4
        # earn three reef points and a waiting shoal through the page's own Python
        page.evaluate("window.pyodide.runPython('import tide_runstate as r; r.state.capacity[\"reduction\"] = 3; r.state.season = 4')")
        page.evaluate("window.pyodide.globals.get('render')()")
        page.evaluate("document.getElementById('reef-board').open = true; document.getElementById('catch-board').open = true")
        page.focus("#reef-tile-2")
        page.keyboard.press("Enter")  # a keyboard user plants a coral
        assert page.evaluate("window.pyodide.runPython('import tide_runstate as r; r.state.reef[2]')") == 1
        assert page.evaluate("document.activeElement.id") == "reef-tile-2"  # focus stays on the tile after the redraw
        funds = page.evaluate("window.pyodide.runPython('import tide_runstate as r; r.state.funds')")
        page.click("#catch-cast-button")
        assert page.evaluate("window.pyodide.runPython('import tide_runstate as r; r.state.funds')") == funds + 35
        assert "Sardine logged" in page.inner_text("#catch-board-body")
        assert page.page_errors == []
        browser.close()
