"""QA-2 regression: on a 360px phone the plant cards' "Aging risk" badges must not push the page sideways."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_aging_badges_fit_a_360px_screen(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.wait_for_function("document.querySelector('#coal-build-button').textContent !== 'Loading...'")
        page.evaluate("document.querySelectorAll('.risk-badge').forEach(badge => { badge.hidden = false; })")
        page.evaluate("document.querySelectorAll('.wear-pct').forEach(wear => { wear.textContent = '100% worn'; })")
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.page_errors == []
        browser.close()
