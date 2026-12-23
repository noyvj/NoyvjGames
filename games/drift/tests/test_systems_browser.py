"""The optional systems in the real page: the buttons are written by Python as HTML and served by one delegated click
listener, which only a real browser proves (a Pyodide proxy, event.target.closest)."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_seasons_button_works_and_the_season_is_written_under_the_round(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.is_hidden("#season-display")
        page.evaluate("document.querySelector('#extras-body').closest('details').open = true")
        page.click("button[data-act='toggle:seasons']")
        page.wait_for_function("!document.getElementById('season-display').hidden")
        assert "Spring" in page.inner_text("#season-display")
        assert page.get_attribute("#region-visual", "data-season") == "spring"
        assert page.get_attribute("button[data-act='toggle:seasons']", "aria-pressed") == "true"
        page.click("#advance-round-button")
        page.wait_for_function("document.getElementById('round-display').innerText.includes('2')")
        assert "Spring" in page.inner_text("#season-display")
        page.click("button[data-act='toggle:seasons']")
        page.wait_for_function("document.getElementById('season-display').hidden")
        assert page.page_errors == []
        browser.close()
