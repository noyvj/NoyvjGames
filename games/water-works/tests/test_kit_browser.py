"""The kit in a real page: achievements, the suggestion ladder, difficulty, settings, About, the Atlas and the tutorial."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_achievements_suggestions_and_difficulty(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-buy="a"]')
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (0/14)"
            page.get_by_role("radio", name="Easy").check()
            page.get_by_test_id("water-works-hint").click()
            assert page.locator("#hint-nudge").is_visible() and page.locator("#hint-hint").is_visible(), "Easy opens two steps"
            page.get_by_test_id("water-works-hint").click()
            page.get_by_test_id("water-works-use").click()
            assert page.locator("#stat-settled").inner_text() == "1/36"
            assert "Settled" not in page.locator("#achievements-toggle-button").inner_text()
            page.locator("#achievements-toggle-button").click()
            assert page.locator("#achievements-list li.earned").count() >= 2
            page.get_by_role("radio", name="Hard").check()
            page.locator('[data-valley="v02"]').click()
            page.get_by_test_id("water-works-hint").click()
            page.get_by_test_id("water-works-hint").click()
            assert page.locator("#hint-button").is_hidden(), "Hard stops at the hint"
            assert page.page_errors == []
        finally:
            browser.close()


def test_panels_settings_and_the_tutorial(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector('[data-buy="a"]')
            page.locator("#settings-toggle-button").click()
            page.locator("#flow-checkbox").uncheck()
            assert page.evaluate("document.documentElement.getAttribute('data-flow')") == "off"
            page.locator("#reduced-motion-checkbox").check()
            page.locator("#text-size-increase-button").click()
            assert page.evaluate("localStorage.getItem('water-works-text-scale')") == "1.1"
            assert page.evaluate("localStorage.getItem('water-works-reduced-motion')") == "true"
            page.locator("#info-page-toggle-button").click()
            assert page.locator("#info-page-sources li").count() >= 10
            page.locator("#atlas-toggle-button").click()
            assert page.locator("#atlas-holder polygon").count() == 36
            assert page.locator('[data-open-valley="v30"]').is_disabled()
            page.locator("#changelog-toggle-button").click()
            assert page.locator("#changelog-entries article").count() >= 1
            page.locator("#tutorial-restart-button").click()
            assert page.get_by_text("The water planner").first.is_visible()
            page.keyboard.press("Escape")
            page.get_by_test_id("tutorial-overlay").wait_for(state="hidden")
            page.locator("#facts-box summary").click()
            assert page.locator("#chapter-facts li").count() >= 2
            assert page.page_errors == []
        finally:
            browser.close()
