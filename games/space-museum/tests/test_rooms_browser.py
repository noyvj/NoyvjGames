"""The floor plan, the suggestion ladder, "Place these", signs and finds in the real page."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_ladder_place_these_sign_and_floor_plan(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('#tray-list [data-object="m.s01"]')
            for _ in range(3):
                page.get_by_test_id("space-museum-hint").click()
            assert page.locator("#room-holder .obj.ghost").count() >= 1
            page.get_by_test_id("space-museum-use").click()
            assert page.locator("#stat-lit").inner_text() == "1/12"
            assert int(page.locator("#stat-finds").inner_text().split("/")[0]) >= 1
            page.locator("#floor-toggle-button").click()
            assert page.locator("#floor-holder .m-node").count() == 12
            assert page.locator("#floor-holder .m-node.lit").count() == 1
            page.locator('#floor-holder [data-go="r12"]').focus()
            page.keyboard.press("Enter")
            assert page.locator("#room-title").inner_text() == "Keeper's Room"
            page.locator("#sign-first").select_option("Quiet")
            page.locator("#sign-second").select_option("Corner")
            page.get_by_test_id("space-museum-sign").click()
            assert page.locator("#sign-line").inner_text() == "The sign says: Quiet Corner"
            page.locator('[data-card="7"]').select_option("Kept")
            assert page.locator('[data-card="7"]').input_value() == "Kept"
            page.locator('#goals-list [data-go="r12"]').first.click()
            assert page.evaluate("document.documentElement.scrollWidth <= 1280")
            assert page.page_errors == []
        finally:
            browser.close()
