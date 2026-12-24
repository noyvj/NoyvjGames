"""The standard kit on the real page: the opening screen and tutorial, keyboard help, theme, text size, What's New, About, and a phone-width pass."""

import pytest

from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def _page(p, base, hash_="", width=1100):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": 800}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html" + hash_)
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_new_game_offers_a_tutorial_that_walks_the_whole_page(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base)
        page.get_by_role("button", name="New Game").click()
        page.get_by_role("button", name="Show me how it works").click()
        titles = []
        for _ in range(20):
            titles.append(page.inner_text("#tutorial-title"))
            page.locator(".tutorial-next-button").click()
            if not page.locator("#tutorial-title").is_visible():
                break
        assert titles[0] == "Quarry Lab" and titles[-1] == "You are ready" and len(titles) == 8, titles
        assert page.page_errors == []
        browser.close()


def test_keyboard_help_theme_about_and_whats_new(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, "#play")
        page.locator("h1").click()
        page.keyboard.press("?")
        assert page.get_by_text("R: run the build").is_visible()
        page.keyboard.press("Escape")
        page.click("#settings-toggle-button")
        before = page.evaluate("getComputedStyle(document.body).color")
        page.click("#theme-setting-button")
        assert page.evaluate("getComputedStyle(document.body).color") != before
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.dataset.textScale") == "1.10"
        page.click("#changelog-toggle-button")
        assert "workshop is open" in page.inner_text("#changelog-entries")
        page.click("#info-page-toggle-button")
        assert "invented" in page.inner_text("#info-page-panel") and page.locator("#info-page-sources a").count() == 2
        assert page.page_errors == []
        browser.close()


def test_start_over_asks_first_and_the_phone_page_does_not_scroll_sideways(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, "#play", width=360)
        page.get_by_test_id("loadout-lab-part-leaf").click()
        for toggle in ("book-toggle-button", "shelf-toggle-button", "achievements-toggle-button", "settings-toggle-button"):
            page.click("#" + toggle)
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0
        page.get_by_test_id("loadout-lab-reset").click()
        assert page.get_by_text("will be erased").is_visible()
        assert page.page_errors == []
        browser.close()
