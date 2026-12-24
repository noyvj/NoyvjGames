"""The standard kit on the real page: the opening screen and tutorial, About, keyboard help, theme, text size, What's New."""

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
            titles.append(page.text_content("#tutorial-title"))
            page.locator(".tutorial-next-button").click()
            if not page.locator("#tutorial-title").is_visible():
                break
        assert titles[0] == "Lantern Ring" and titles[-1] == "You are ready" and len(titles) == 7, titles
        assert page.page_errors == []
        browser.close()


def test_about_keyboard_help_theme_text_size_and_whats_new(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, "#play")
        page.click("#info-page-toggle-button")
        about = page.text_content("#info-page-panel")
        assert "Privacy" in about and "no leaderboard" in about and "invented" in about
        page.locator("h1").click()
        page.keyboard.press("?")
        assert page.get_by_text("the ring before and after").is_visible()
        page.keyboard.press("Escape")
        page.click("#settings-toggle-button")
        before = page.evaluate("getComputedStyle(document.body).color")
        page.click("#theme-setting-button")
        assert page.evaluate("getComputedStyle(document.body).color") != before
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.dataset.textScale") == "1.10"
        page.check("#reduced-motion-checkbox")
        page.click("#ring-row [data-ring='1']")
        assert page.get_attribute("#station-holder svg", "viewBox") != "0 0 600 600"
        page.click("#changelog-toggle-button")
        assert "Lantern Ring" in page.text_content("#changelog-entries")
        assert page.page_errors == []
        browser.close()


def test_an_achievement_toast_and_panel(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, "#play")
        page.click("#achievements-toggle-button")
        assert page.locator("#achievements-list li").count() == 14
        page.click("#visit-toggle-button")
        page.click("[data-crew='otter']")
        page.wait_for_function("document.querySelector('#toast').textContent.includes('Achievement unlocked: First Visit')"
                               " || document.querySelector('#announce').textContent.includes('First Visit')")
        assert page.locator("#achievements-list li.earned [data-achievement-label]").all_text_contents()
        assert page.page_errors == []
        browser.close()
