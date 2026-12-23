"""Milestone 7 on the real Desktop page: it boots, the lesson is the stage, the side column holds the suggestion box and goals, a lesson can be
trained and tested, the Lessons window opens from its icon and the page never scrolls sideways."""
import pytest
from browser_helpers import READY  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_pc(p, base, width=1440, height=900):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_the_desktop_page_boots_and_plays_a_lesson(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.wait_for_selector("#pc-stage #lesson-panel")
        assert page.locator("#pc-side #hint-box").count() == 1 and page.locator("#pc-side #goals").count() == 1
        assert page.evaluate("document.documentElement.scrollHeight <= window.innerHeight + 2")          # no page scroll
        page.click("#train-button")
        page.click("#test-button")
        page.wait_for_selector("#pc-side #result-box", state="visible")
        page.click(".pc-icon-button[aria-label^=Achievements]")
        page.wait_for_selector("#achievements-panel", state="visible")
        assert page.locator("#achievements-list li").count() == 14
        assert page.page_errors == []
        browser.close()


def test_the_desktop_page_has_no_sideways_scroll_at_a_narrow_window(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base, 1024, 700)
        assert page.evaluate("document.documentElement.scrollWidth") <= 1024
        page.click(".pc-icon-button[aria-label^=Lessons]")
        page.wait_for_selector("#lessons-panel", state="visible")
        assert page.locator("#shelf-list .shelf-block").count() == 5
        browser.close()
