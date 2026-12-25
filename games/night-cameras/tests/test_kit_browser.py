"""The page at a phone's width: notes, the keyboard, the settings, panels and the fit of everything."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")

SMALL = """Array.from(document.querySelectorAll('#game button, #game select')).filter(e => e.offsetParent &&
  (e.getBoundingClientRect().height < 43.5 || e.getBoundingClientRect().width < 43.5)).map(e => e.id || e.className)"""


def test_a_phone_fits_and_notes_keys_and_settings_work(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            skip = page.locator("button:has-text('Skip')")
            if skip.count() and skip.first.is_visible():
                skip.first.click()
            page.keyboard.press("n")
            page.keyboard.press("2")
            assert page.get_by_test_id("night-cameras-camera-2").get_attribute("aria-pressed") == "true"
            page.get_by_test_id("night-cameras-cell-marta-1").click()
            page.get_by_test_id("night-cameras-room-hall").click()
            assert "Hal" in page.get_by_test_id("night-cameras-cell-marta-1").inner_text() or "Bac" in page.get_by_test_id(
                "night-cameras-cell-marta-1").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth - window.innerWidth") <= 0
            assert page.evaluate(SMALL) == []
            page.locator("#settings-toggle-button").click()
            page.locator("#scanlines-checkbox").uncheck()
            assert page.evaluate("document.documentElement.getAttribute('data-scanlines')") == "off"
            page.locator("#display-reset-button").click()
            assert page.evaluate("document.documentElement.getAttribute('data-scanlines')") == "on"
            for name in ("book", "map", "achievements", "changelog", "info-page"):
                page.locator("#%s-toggle-button" % name).click()
                assert page.locator("#%s-panel" % name).is_visible()
                page.locator("#%s-toggle-button" % name).click()
            page.locator("#reset-button").click()
            page.wait_for_selector("#confirm-dialog-box")
            assert page.page_errors == []
        finally:
            browser.close()
