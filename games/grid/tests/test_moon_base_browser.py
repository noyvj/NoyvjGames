"""R4-PG-11 in a real browser."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

NOTICE = "() => document.querySelector('#deck-notices').innerText.includes(%r)"


def test_the_moon_scenario_shows_its_line_and_locks_buttons(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#coal-build-button').textContent !== 'Loading...'")
        for _ in range(5):
            page.click("#scenario-toggle-button")
        page.wait_for_function(NOTICE % "Lunar day")
        assert page.is_disabled("#wind-build-button") and page.is_disabled("#coal-build-button")
        page.click("#advance-round-button")
        page.wait_for_function(NOTICE % "Lunar night")
        assert page.page_errors == []
        browser.close()
