"""The standard kit on the real page: the opening screen and tutorial, keyboard help, theme, text size, effects, What's New and About."""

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
        assert titles[0] == "Calder Weir" and titles[-1] == "You are ready" and len(titles) == 9, titles
        assert page.page_errors == []
        browser.close()


def test_keyboard_help_theme_effects_about_and_whats_new(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, "#play")
        page.locator("h1").click()
        page.keyboard.press("?")
        assert page.get_by_text("B or Backspace: rewind one answer").is_visible()
        page.keyboard.press("Escape")
        page.click("#settings-toggle-button")
        before = page.evaluate("getComputedStyle(document.body).color")
        page.click("#theme-setting-button")
        assert page.evaluate("getComputedStyle(document.body).color") != before
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.dataset.textScale") == "1.10"
        page.uncheck("#cards-checkbox")
        assert not page.locator("#log .card-note").first.is_visible()
        page.uncheck("#ripple-checkbox")
        assert page.evaluate("getComputedStyle(document.querySelector('.jar-water')).animationName") == "none"
        page.click("#changelog-toggle-button")
        assert "Calder Weir" in page.inner_text("#changelog-entries")
        page.click("#info-page-toggle-button")
        assert "invented" in page.inner_text("#info-page-panel") and page.locator("#info-page-sources a").count() == 16
        assert page.page_errors == []
        browser.close()
