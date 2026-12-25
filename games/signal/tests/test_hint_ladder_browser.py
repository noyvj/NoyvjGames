"""QI-54: the hint ladder on the real page at 320px."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_ladder_reveals_a_nudge_then_a_hint_and_fits(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=800)
        page.wait_for_function("window.SignalPage.engineReady")
        page.click("#board .cell[data-r='4'][data-c='4']")
        ask = page.locator("#hint-slot .noyvj-hints-ask")
        ask.wait_for(state="visible", timeout=60000)
        ask.click()
        ask.click()
        assert page.locator("#hint-slot .noyvj-hints-item").count() == 2
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
