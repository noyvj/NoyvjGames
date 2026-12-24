"""G-10: keyboard play in a real browser. Focus is never dropped to the top of the page when a button switches itself
off, and the Story switch shows a focus ring."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_spending_everything_from_the_keyboard_keeps_focus(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#output-invest-button').textContent !== 'Loading...'")
        page.focus("#output-invest-button")
        for _ in range(40):
            page.keyboard.press("Enter")
            if page.evaluate("document.getElementById('output-invest-button').disabled"):
                break
        assert page.evaluate("document.getElementById('output-invest-button').disabled")
        page.wait_for_function("document.activeElement && document.activeElement !== document.body")
        assert page.evaluate("document.activeElement.disabled") is False
        page.focus("#advance-round-button")
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none"
        assert page.page_errors == []
        browser.close()
