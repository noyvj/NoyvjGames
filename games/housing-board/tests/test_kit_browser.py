"""The kit in a real page: achievements, the suggestion ladder, difficulty, settings, About, the Case Book, Fair Hearing and the tutorial."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_achievements_suggestions_and_difficulty(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("[data-choose]")
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (0/14)"
            for voice in ("tenants", "access", "finance", "landlords", "neighbour"):
                page.locator('[data-rule="%s"]' % voice).click()
            assert page.locator("#voices-list details[open]").count() == 5
            assert page.locator("#achievements-toggle-button").inner_text() == "Achievements (1/14)"
            page.get_by_role("radio", name="Easy").check()
            page.get_by_test_id("housing-board-hint").click()
            assert page.locator("#hint-nudge").is_visible() and page.locator("#hint-hint").is_visible(), "Easy opens two steps"
            page.get_by_test_id("housing-board-hint").click()
            page.get_by_test_id("housing-board-use").click()
            assert page.locator("#stat-settled").inner_text() == "1/30"
            page.locator("#achievements-toggle-button").click()
            assert page.locator("#achievements-list li.earned").count() >= 3
            page.get_by_role("radio", name="Hard").check()
            page.locator('[data-round="r02"]').click()
            page.get_by_test_id("housing-board-hint").click()
            page.get_by_test_id("housing-board-hint").click()
            assert page.locator("#hint-button").is_hidden(), "Hard stops at the hint"
            assert page.page_errors == []
        finally:
            browser.close()


def test_panels_settings_facts_and_the_tutorial(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("[data-choose]")
            page.locator("#settings-toggle-button").click()
            page.locator("#arrive-checkbox").uncheck()
            assert page.evaluate("document.documentElement.getAttribute('data-arrive')") == "off"
            page.locator("#reduced-motion-checkbox").check()
            page.locator("#text-size-increase-button").click()
            assert page.evaluate("localStorage.getItem('housing-board-text-scale')") == "1.1"
            assert page.evaluate("localStorage.getItem('housing-board-reduced-motion')") == "true"
            page.locator("#info-page-toggle-button").click()
            assert page.locator("#info-page-sources li").count() >= 11
            page.locator("#casebook-toggle-button").click()
            assert page.locator("#town-holder g.hb-house").count() == 30
            assert page.locator('[data-open-round="r30"]').is_disabled()
            page.locator("#changelog-toggle-button").click()
            assert page.locator("#changelog-entries article").count() >= 1
            page.locator("#tutorial-restart-button").click()
            assert page.get_by_text("The clerk's desk").first.is_visible()
            page.keyboard.press("Escape")
            page.get_by_test_id("tutorial-overlay").wait_for(state="hidden")
            page.locator("#facts-box summary").click()
            assert page.locator("#chapter-facts li").count() >= 2
            assert page.page_errors == []
        finally:
            browser.close()
