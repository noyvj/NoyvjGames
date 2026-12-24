"""QI-54: the hint ladder on the real page at 320px."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_ladder_reveals_a_nudge_and_a_hint_and_fits(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=800)
        page.wait_for_selector("#chart-holder svg", timeout=60000)
        ask = page.locator("#hint-slot .noyvj-hints-ask")
        ask.scroll_into_view_if_needed()
        ask.click()
        ask.click()
        assert page.locator("#hint-slot .noyvj-hints-item").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
