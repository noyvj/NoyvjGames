"""Milestone 6 on the real page: the achievements panel lists fourteen with their numbers, and clearing the first lesson shows the toast once."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_panel_lists_fourteen_and_the_first_clear_shows_a_toast(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#achievements-toggle-button")
        page.wait_for_selector("#achievements-list li", state="visible")
        assert page.locator("#achievements-list li").count() == 14
        assert "0 of 14" in page.inner_text("#achievements-count")
        assert "0 of 1" in page.inner_text("[data-achievement-id=first_lesson]")
        page.click("#achievements-toggle-button")
        page.click("#train-button")
        page.click("#test-button")
        page.wait_for_function("document.querySelector('#toast').textContent.indexOf('Achievement unlocked: First Lesson.') >= 0")
        page.click("#achievements-toggle-button")
        assert "Earned" in page.inner_text("[data-achievement-id=first_lesson]")
        assert page.is_visible("[data-achievement-id=first_lesson].earned") and "1 of 14" in page.inner_text("#achievements-count")
        assert page.page_errors == []
        browser.close()


def test_the_trophies_button_fits_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.is_visible("#achievements-toggle-button")
        browser.close()
