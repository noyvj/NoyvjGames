"""The kit in a real page: difficulty, settings, About, What's New, the tutorial and the start-over question."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_panels_settings_difficulty_tutorial_and_start_over(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('#tray-list [data-object="m.s01"]')
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (0/14)"
            page.locator('#tray-list [data-object="m.s02"]').click()
            page.locator('#room-holder [data-slot="4"]').click()
            assert "Achievement unlocked: First Plinth." in page.locator("#toast").inner_text()
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (1/14)"
            page.locator("#achievements-toggle-button").click()
            assert page.locator('#achievements-list li.earned[data-achievement-id="first_plinth"]').count() == 1
            page.locator("#achievements-toggle-button").click()
            page.get_by_role("radio", name="Easy").check()
            assert page.locator("#tray-list .badge.helps").count() >= 1
            page.get_by_role("radio", name="Normal").check()
            page.locator("#settings-toggle-button").click()
            page.locator("#motes-checkbox").uncheck()
            page.locator("#glow-checkbox").uncheck()
            page.locator("#reduced-motion-checkbox").check()
            page.locator("#text-size-increase-button").click()
            assert page.evaluate("document.documentElement.getAttribute('data-motes')") == "off"
            assert page.evaluate("localStorage.getItem('space-museum-text-scale')") == "1.1"
            assert page.evaluate("localStorage.getItem('space-museum-reduced-motion')") == "true"
            page.locator("#info-page-toggle-button").click()
            assert page.locator("#reads-list li").count() == 3
            page.locator("#changelog-toggle-button").click()
            assert page.locator("#changelog-entries article").count() >= 1
            page.locator("#tutorial-restart-button").click()
            assert page.get_by_text("The curator").first.is_visible()
            page.keyboard.press("Escape")
            page.get_by_test_id("tutorial-overlay").wait_for(state="hidden")
            page.locator('#tray-list [data-object="m.s01"]').click()
            page.locator('#room-holder [data-slot="1"]').click()
            if page.locator("#settings-panel").is_hidden():
                page.locator("#settings-toggle-button").click()
            page.locator("#reset-button").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Clear them").click()
            assert "Felt Slipper" not in page.locator("#slot-list").inner_text()
            assert page.page_errors == []
        finally:
            browser.close()


def test_new_game_on_the_opening_screen_asks_before_emptying(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('#tray-list [data-object="m.s01"]')
            page.locator('#tray-list [data-object="m.s01"]').click()
            page.locator('#room-holder [data-slot="1"]').click()
            page.goto(base + "index.html")
            page.locator('#opening-screen [data-action="new"]').click(timeout=90000)
            page.get_by_role("button", name="Skip, just play").click()
            page.locator("#confirm-dialog-overlay").get_by_role("button", name="Cancel").click()
            assert "Felt Slipper" in page.locator("#slot-list").inner_text(), "Cancel keeps the museum"
            assert page.page_errors == []
        finally:
            browser.close()
