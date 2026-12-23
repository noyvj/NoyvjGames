"""Achievements in the real page: clearing the first bay shows the toast, the panel lists all fourteen with numbers and the button carries the count."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

KEYS = {"U": "ArrowUp", "D": "ArrowDown", "L": "ArrowLeft", "R": "ArrowRight"}


def test_clearing_the_first_bay_unlocks_two_achievements_and_shows_them(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.inner_text("#achievements-toggle-button") == "Achievements (0/14)"
        page.click("#achievements-toggle-button")
        assert len(page.query_selector_all("#achievements-list li")) == 14 and page.inner_text("#achievements-count") == "0 of 14 achievements earned"
        page.click("#achievements-toggle-button")
        for d in "DRDL":
            page.keyboard.press(KEYS[d])
        page.wait_for_selector("#verdict-card", state="visible")
        assert "Achievement unlocked" in page.inner_text("#toast")
        assert page.inner_text("#achievements-toggle-button") == "Achievements (2/14)"
        page.click("#achievements-toggle-button")
        earned = page.query_selector_all("#achievements-list li.earned")
        assert [e.get_attribute("data-achievement-id") for e in earned] == ["first_delivery", "nothing_wasted"]
        assert page.page_errors == []
        browser.close()
