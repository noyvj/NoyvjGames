"""The standard kit on the real page: the opening screen and tutorial, About with its live read and its fallback, keyboard help, theme, What's New."""

import json

import pytest

from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def _page(p, base, wiki, hash_="", width=1100):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": 800}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    ctx.route("**/en.wikipedia.org/**", wiki)
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html" + hash_)
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_new_game_offers_a_tutorial_that_walks_the_whole_page(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, lambda r: r.abort())
        page.get_by_role("button", name="New Game").click()
        page.get_by_role("button", name="Show me how it works").click()
        titles = []
        for _ in range(20):
            titles.append(page.inner_text("#tutorial-title"))
            page.locator(".tutorial-next-button").click()
            if not page.locator("#tutorial-title").is_visible():
                break
        assert titles[0] == "Listening post Needle" and titles[-1] == "You are ready" and len(titles) == 9, titles
        assert page.page_errors == []
        browser.close()


def test_about_reads_live_and_falls_back(base):
    def wiki(route):
        if "Regular_expression" in route.request.url:
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"extract": "A pattern of characters. A second sentence."}))
        else:
            route.abort()

    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, wiki, "#play")
        page.click("#info-page-toggle-button")
        page.wait_for_function("document.querySelector('#info-live').textContent.includes('Read live on')")
        page.wait_for_function("document.querySelector('#info-live').textContent.includes('could not be read')")
        assert "1951" in page.inner_text("#info-page-panel")
        assert page.page_errors == []
        browser.close()


def test_keyboard_help_theme_and_whats_new(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, lambda r: r.abort(), "#play")
        page.locator("h1").click()
        page.keyboard.press("?")
        assert page.get_by_text("go to the pattern field").is_visible()
        page.keyboard.press("Escape")
        page.click("#settings-toggle-button")
        before = page.evaluate("getComputedStyle(document.body).color")
        page.click("#theme-setting-button")
        assert page.evaluate("getComputedStyle(document.body).color") != before
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.dataset.textScale") == "1.10"
        page.click("#changelog-toggle-button")
        assert "Needle" in page.inner_text("#changelog-entries")
        assert page.page_errors == []
        browser.close()
