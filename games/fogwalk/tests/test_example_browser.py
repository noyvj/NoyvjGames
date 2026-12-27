"""The real page in headless Chromium: walk a valley by keyboard and clicks, reload, and a narrow screen."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_a_lantern_set_by_keyboard_survives_a_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.get_by_test_id("fogwalk-start").click()
            page.wait_for_selector("#ground [data-cell]")
            page.keyboard.press("ArrowUp")
            page.keyboard.press("l")
            assert page.locator("#ground .cell.lamp").count() == 1
            page.reload()
            page.wait_for_function("document.querySelectorAll('#ground .cell.lamp').length === 1", timeout=90000)
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_valley_fits_a_narrow_screen(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.locator('#board [data-valley="v12"]').click()
            page.wait_for_selector("#ground [data-cell]")
            assert page.evaluate("document.documentElement.scrollWidth <= 360")
            assert page.locator("#ground [data-cell]").first.bounding_box()["width"] >= 30
            assert page.page_errors == []
        finally:
            browser.close()
