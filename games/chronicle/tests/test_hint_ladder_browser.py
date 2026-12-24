"""QI-54: the hint ladder on the real page at 320px."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_ladder_reveals_a_nudge_and_a_hint_and_fits(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=800)
        ask = page.locator("#hint-slot .noyvj-hints-ask")
        ask.wait_for(state="visible", timeout=60000)
        ask.scroll_into_view_if_needed()
        ask.click()
        ask.click()
        assert page.locator("#hint-slot .noyvj-hints-item").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_the_ladder_follows_the_mode_tab(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=800)
        page.locator("#hint-slot .noyvj-hints-ask").wait_for(state="visible", timeout=60000)
        page.click("#mode-review-button")
        page.wait_for_function("!document.getElementById('review-panel').hidden")
        assert page.evaluate("document.getElementById('hint-slot').parentNode.id") == "review-board"
        page.click("#mode-timeline-button")
        page.wait_for_function("document.getElementById('hint-slot').parentNode.id === 'puzzle-panel'")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
