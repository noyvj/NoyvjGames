"""The hint ladder and the goals strip in the real page: each rung opens only on a press, the answer draws a path, Play it asks first and clears the bay."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_ladder_opens_one_rung_per_press_and_play_it_clears_the_bay(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        assert page.inner_text("#hint-button") == "Would you like a suggestion?"
        assert not page.is_visible("#hint-nudge") and not page.is_visible("#hint-hint") and not page.is_visible("#play-answer-button")
        assert len(page.query_selector_all("#goals-list li")) == 3
        page.click("#hint-button")
        assert page.is_visible("#hint-nudge") and not page.is_visible("#hint-hint")
        page.click("#hint-button")
        assert page.is_visible("#hint-hint") and page.locator(".zg-ghost-arrow").count() == 1
        page.click("#hint-button")
        assert page.locator(".zg-ghost-dot").count() == 4 and len(page.query_selector_all("#hint-answer-list li")) == 4
        page.click("#play-answer-button")
        page.wait_for_selector("#confirm-dialog-box", state="visible")
        assert "Play the whole answer from here?" in page.inner_text("#confirm-dialog-message")
        page.click("#confirm-dialog-confirm")
        page.wait_for_selector("#verdict-card", state="visible")
        assert "Par medal" in page.inner_text("#verdict-text") and page.inner_text("#stat-par") == "1"
        assert page.inner_text("#verdict-line") != ""
        assert page.page_errors == []
        browser.close()
