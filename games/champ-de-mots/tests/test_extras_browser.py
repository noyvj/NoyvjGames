"""The small tools built in Python (champ_extras.py), driven in the real page: open the panel, use it, and check
nothing overflows a phone screen and the page raised no errors. One test per tool, one page boot each."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from browser_helpers import open_game  # noqa: E402

NO_SIDEWAYS_SCROLL = "document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1"


def test_study_timer_starts_runs_and_stops_on_a_phone_without_errors(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#focus-toggle-button")
        page.wait_for_selector("#focus-panel", state="visible")
        page.click("#focus-length-15-button")
        assert page.get_attribute("#focus-length-15-button", "aria-pressed") == "true"
        page.click("#focus-start-button")
        page.wait_for_selector("#focus-time-line")
        assert page.inner_text("#focus-time-line") == "Time left: 15:00"
        page.wait_for_function("document.querySelector('#focus-time-line').innerText !== 'Time left: 15:00'", timeout=5000)
        assert page.evaluate(NO_SIDEWAYS_SCROLL)
        page.click("#focus-stop-button")
        assert "Nothing is lost" in page.inner_text("#focus-message")
        assert page.errors == []
        browser.close()
