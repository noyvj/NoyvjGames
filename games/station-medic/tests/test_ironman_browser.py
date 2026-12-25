"""QI-53: the Ironman switch on the real page: off by default, blocks Undo and Restore, badges a clean run, fits 320px."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_ironman_run_blocks_restoring_and_earns_a_badge(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=800)
        switch = page.locator("#ironman-slot input[role='switch']")
        assert not switch.is_checked()
        page.locator("#ironman-slot .noyvj-ironman-row").click()
        assert switch.is_checked()
        page.click("#drawer-tab")                       # a phone keeps the treatments in a bottom drawer
        page.click("[data-testid='station-medic-treat-0']")
        page.wait_for_selector("#result-card", state="visible")
        assert "Ironman badge earned" in page.inner_text("#result-text")
        assert "Ironman badges: 1 of 60" in page.inner_text("#iron-line")
        page.click("#restore-button")
        assert "cannot be undone" in page.inner_text(".noyvj-ironman-notice")
        assert page.is_visible("#result-card")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
