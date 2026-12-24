"""The front door on the real page: the opening screen, the tutorial offer, About (with its live read, or its stored note), Settings and the keys."""

import pytest

from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def test_opening_screen_tutorial_about_and_keys(base):
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "index.html")
        page.wait_for_function(READY, timeout=90000)
        page.click('#opening-screen [data-action="new"]')
        page.click('#opening-screen [data-action="tutorial-yes"]')
        page.wait_for_selector("#tutorial-card")
        for _ in range(12):
            if page.locator("#tutorial-overlay").is_hidden() or not page.locator('[data-testid="tutorial-next"]').count():
                break
            page.click('[data-testid="tutorial-next"]')
        page.click("#info-page-toggle-button")
        page.wait_for_function("document.querySelectorAll('#info-live .info-page-source-note, #info-live .note').length >= 3", timeout=20000)
        assert page.locator("#info-page-sources li").count() == 5
        page.click("#info-page-toggle-button")
        page.click("#settings-toggle-button")
        page.check("#high-contrast-checkbox")
        page.click("#text-size-increase-button")
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "no sideways scroll at a phone width, larger text"
        page.click("#settings-toggle-button")
        page.locator("body").press("n")
        assert "item 2 of 8" in page.inner_text("#sheet-label")
        page.locator("body").press("h")
        assert page.locator("#hint-nudge").is_visible()
        assert not errors, errors
        browser.close()
