"""The standard kit on the real page: opening screen and tutorial, keyboard help, theme, text size, What's New, About, the Archive and the Desktop page."""

import pytest

from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def _page(p, base, path="index.html", hash_="", width=1100, height=800):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + path + hash_)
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
        assert titles[0] == "Tern Station" and titles[-1] == "You are ready" and len(titles) == 8, titles
        assert page.page_errors == []
        browser.close()


def test_keyboard_help_theme_about_and_whats_new(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, hash_="#play")
        page.locator("h1").click()
        page.keyboard.press("?")
        assert page.get_by_text("put that loose scrap").is_visible()
        page.keyboard.press("Escape")
        page.click("#settings-toggle-button")
        before = page.evaluate("getComputedStyle(document.body).color")
        page.click("#theme-setting-button")
        assert page.evaluate("getComputedStyle(document.body).color") != before
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.dataset.textScale") == "1.10"
        page.click("#changelog-toggle-button")
        assert "Tern Station" in page.inner_text("#changelog-entries")
        page.click("#info-page-toggle-button")
        assert "invented" in page.inner_text("#info-page-panel") and page.locator("#info-page-sources a").count() == 2
        assert page.page_errors == []
        browser.close()


def test_the_archive_drawers_and_the_station_story(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, hash_="#play")
        for _ in range(3):
            page.get_by_test_id("memory-archivist-hint").click()
        page.click("#answer-button")
        page.click("#archive-toggle-button")
        page.click('[data-drawer="k1"]')
        assert page.inner_text("#drawer-text").startswith("Bram made")
        page.click("#drawer-close-button")
        assert not page.locator("#drawer-open").is_visible() and "1 read to the end" in page.inner_text("#archive-summary")
        page.click("#timeline-button")
        assert page.locator("#timeline li").count() == 40 and page.locator("#timeline li.dark").count() == 39
        assert page.page_errors == []
        browser.close()


def test_the_desktop_page_plays_and_fits_the_window(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, path="pc.html", hash_="#play", width=1440, height=900)
        page.wait_for_selector("#tray .scrap")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator("#tray [data-act='add']").first.click()
        assert page.locator("#strip .scrap").count() == 1
        page.locator(".pc-icon-button").first.click()
        assert page.locator("#archive-panel").is_visible()
        assert page.locator("#check-button").is_visible()
        assert page.page_errors == []
        browser.close()
