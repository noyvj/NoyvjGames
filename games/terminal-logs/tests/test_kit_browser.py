"""The standard kit on the real page: the opening screen and tutorial, About with its live read and fallback, keyboard help, theme, the Story toggle,
and an ending reached through the hint button."""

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
        assert titles[0] == "ORRERY-7" and titles[-1] == "You are ready" and len(titles) == 10, titles
        assert page.page_errors == []
        browser.close()


def test_about_reads_live_and_falls_back(base):
    def wiki(route):
        if route.request.url.endswith("/Grep"):
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"extract": "A search tool. A second sentence."}))
        else:
            route.abort()

    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, wiki, "#play")
        page.click("#info-page-toggle-button")
        page.wait_for_function("document.querySelector('#info-live').textContent.includes('Read live on')")
        page.wait_for_function("document.querySelector('#info-live').textContent.includes('could not be read')")
        assert "g/re/p" in page.inner_text("#info-page-panel")
        assert page.page_errors == []
        browser.close()


def test_keyboard_theme_story_toggle_and_whats_new(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, lambda r: r.abort(), "#play")
        page.locator("h1").click()
        page.keyboard.press("?")
        assert page.get_by_text("rewind one step").first.is_visible()
        page.keyboard.press("Escape")
        page.locator("h1").click()
        page.keyboard.press("/")
        assert page.evaluate("document.activeElement.id") == "command-input"
        assert page.locator("#screen .daemon-line").first.is_visible()
        page.click("#story-toggle")
        assert not page.locator("#screen .daemon-line").first.is_visible()
        page.click("#settings-toggle-button")
        before = page.evaluate("getComputedStyle(document.body).color")
        page.click("#theme-setting-button")
        assert page.evaluate("getComputedStyle(document.body).color") != before
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.dataset.textScale") == "1.10"
        page.click("#changelog-toggle-button")
        assert "ORRERY-7" in page.inner_text("#changelog-entries")
        assert page.page_errors == []
        browser.close()


def test_the_hint_button_plays_to_an_ending_and_it_can_be_undone(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, lambda r: r.abort(), "#play", width=320)
        for _ in range(12):
            if page.locator("#ending-card").is_visible():
                break
            for _rung in range(3):
                page.click("#hint-button")
            page.click("#hint-do")
        assert "Relief Crew" in page.inner_text("#ending-title")
        assert page.locator("#stat-endings").inner_text() == "1/5"
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        page.click("#ending-rewind-button")
        assert not page.locator("#ending-card").is_visible()
        page.click("#index-toggle-button")
        page.click("#book-toggle-button")
        assert "Relief Crew" in page.inner_text("#book-entries")
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
