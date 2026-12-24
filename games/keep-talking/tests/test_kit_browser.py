"""The standard kit on the real page: the opening screen and tutorial, About with its live read and its fallback, keyboard help, theme, What's New,
and an achievement toast."""

import json

import pytest

import jobs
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
        assert titles[0] == "The Tern Locker" and titles[-1] == "You are ready" and len(titles) == 9, titles
        assert page.page_errors == []
        browser.close()


def test_about_reads_live_and_falls_back(base):
    def wiki(route):
        if "Information_gap_task" in route.request.url:
            route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                          body=json.dumps({"extract": "A teaching technique. A second sentence."}))
        else:
            route.abort()

    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, wiki, "#play")
        page.click("#info-page-toggle-button")
        page.wait_for_function("document.querySelector('#info-live').textContent.includes('Read live on')")
        page.wait_for_function("document.querySelector('#info-live').textContent.includes('could not be read')")
        assert "information gap" in page.inner_text("#info-page-panel").lower()
        assert page.page_errors == []
        browser.close()


def test_keyboard_help_theme_whats_new_and_a_toast(base):
    with sync_api.sync_playwright() as p:
        browser, page = _page(p, base, lambda r: r.abort(), "#play")
        page.wait_for_function("document.querySelector('#changelog-toggle-button').textContent.includes('(1)')")
        page.click("#settings-toggle-button")
        before = page.evaluate("document.documentElement.getAttribute('data-theme')")
        page.click("#theme-setting-button")
        assert page.evaluate("document.documentElement.getAttribute('data-theme')") != before
        page.click("#glow-checkbox")
        assert page.evaluate("document.documentElement.getAttribute('data-glow')") == "off"
        page.keyboard.press("Escape")
        page.locator("h1").click()
        page.keyboard.press("?")
        assert "the next hint" in page.inner_text("body")
        page.keyboard.press("Escape")
        for i, module in enumerate(jobs.modules("c1j1")):
            page.evaluate("i => window.KeepTalkingApp.send({action: 'module', i: i})", i)
            page.evaluate("a => window.KeepTalkingApp.send({action: 'answer', value: a})", module["answer"])
        assert "Achievement unlocked: First Lock" in page.inner_text("#toast")
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_function("document.querySelector('#stat-jobs').textContent === '1/36'")
        assert page.page_errors == []
        browser.close()
