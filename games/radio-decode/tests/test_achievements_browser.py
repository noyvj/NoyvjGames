"""Achievements in the real page: filing the first message shows the toast, the panel lists all fourteen with numbers and the button carries the count."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py
from test_example_browser import read_first_message

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_filing_the_first_message_unlocks_one_achievement_and_shows_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.inner_text("#achievements-toggle-button") == "Achievements (0/14)"
        page.click("#achievements-toggle-button")
        assert len(page.query_selector_all("#achievements-list li")) == 14 and page.inner_text("#achievements-count") == "0 of 14 achievements earned"
        page.click("#achievements-toggle-button")
        read_first_message(page)
        page.click("#file-button")
        page.wait_for_selector("#verdict-card", state="visible")
        assert "Achievement unlocked: First Signal" in page.inner_text("#toast")
        assert page.inner_text("#achievements-toggle-button") == "Achievements (1/14)"
        page.click("#achievements-toggle-button")
        earned = page.query_selector_all("#achievements-list li.earned")
        assert [e.get_attribute("data-achievement-id") for e in earned] == ["first_signal"]
        assert page.page_errors == []
        browser.close()
