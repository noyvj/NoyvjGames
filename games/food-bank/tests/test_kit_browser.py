"""The kit in a real page: achievements, the suggestion ladder, difficulty, settings, About, the Wall, a refused food and the tutorial."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_achievements_suggestions_and_difficulty(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-add="rice"]')
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (0/14)"
            page.get_by_role("radio", name="Easy").check()
            page.get_by_test_id("food-bank-hint").click()
            assert page.locator("#hint-nudge").is_visible() and page.locator("#hint-hint").is_visible(), "Easy opens two steps"
            page.get_by_test_id("food-bank-hint").click()
            page.get_by_test_id("food-bank-use").click()
            assert page.locator("#stat-covered").inner_text() == "1/36"
            page.locator("#achievements-toggle-button").click()
            assert page.locator("#achievements-list li.earned").count() >= 2
            page.get_by_role("radio", name="Hard").check()
            page.locator('[data-week="w02"]').click()
            page.get_by_test_id("food-bank-hint").click()
            page.get_by_test_id("food-bank-hint").click()
            assert page.locator("#hint-button").is_hidden(), "Hard stops at the hint"
            assert page.page_errors == []
        finally:
            browser.close()


def test_panels_settings_refusal_and_the_tutorial(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-add="rice"]')
            page.locator("#settings-toggle-button").click()
            page.locator("#glow-checkbox").uncheck()
            assert page.evaluate("document.documentElement.getAttribute('data-glow')") == "off"
            page.locator("#reduced-motion-checkbox").check()
            page.locator("#text-size-increase-button").click()
            assert page.evaluate("localStorage.getItem('food-bank-text-scale')") == "1.1"
            assert page.evaluate("localStorage.getItem('food-bank-reduced-motion')") == "true"
            page.locator("#info-page-toggle-button").click()
            assert page.locator("#info-page-sources li").count() >= 12 and page.locator("#views-list li").count() == 4
            page.locator("#wall-toggle-button").click()
            assert page.locator("#wall-holder .fb-jar").count() == 36
            assert page.locator('[data-open-week="w30"]').is_disabled()
            page.locator("#changelog-toggle-button").click()
            assert page.locator("#changelog-entries article").count() >= 1
            page.locator('[data-season="6"]').click()
            assert "Opens when" in page.locator("#toast").inner_text()
            page.locator('[data-week="w03"]').click()
            blocked = page.locator(".food.blocked")
            if blocked.count():
                blocked.first.click()
                assert "shelf" in page.get_by_test_id("food-bank-box-status").inner_text()
            page.locator("#tutorial-restart-button").click()
            assert page.get_by_text("Larch Street Pantry").first.is_visible()
            page.keyboard.press("Escape")
            page.get_by_test_id("tutorial-overlay").wait_for(state="hidden")
            page.locator("#facts-box summary").click()
            assert page.locator("#season-facts li").count() >= 2
            assert page.page_errors == []
        finally:
            browser.close()
