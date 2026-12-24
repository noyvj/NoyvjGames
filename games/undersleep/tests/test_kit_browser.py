"""Story, Make it you, saving in this browser and the Desktop boot, in a real page."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_story_name_and_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 390, 800)
        try:
            page.click("#ways-details summary")
            page.click('[data-key="m-story"]')
            page.click('[data-testid="undersleep-story-homebody"]')
            assert page.locator("#pending-card").is_visible()
            page.click("#pending-choices button >> nth=0")
            page.click("#run-button")
            assert "Sunny: how the day went" in page.locator("#debrief-title").inner_text()
            page.click("#debrief-close")
            assert page.locator("#who-name").inner_text() != "Sunny"      # a day in somebody else's shoes
            page.click("#you-details summary")
            page.fill("#you-name", "Robin")
            page.click("#you-name-button")
            page.reload()
            page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
            assert page.locator("#you-name").input_value() == "Robin"
            assert page.page_errors == []
        finally:
            browser.close()


def test_keyboard_moves_a_block(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base, 1100, 800)
        try:
            first = page.locator(".block-row >> nth=0")
            before = first.locator(".block-time").inner_text()
            first.focus()
            page.keyboard.press("ArrowRight")
            assert page.locator(".block-row >> nth=0 >> .block-time").inner_text() != before
            assert page.evaluate("document.activeElement.classList.contains('block-row')")
            page.keyboard.press("Delete")
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_desktop_boot_runs_a_day(base):
    with playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            context = browser.new_context(viewport={"width": 1366, "height": 800}, service_workers="block")
            context.route("**/*fastapicloud*/**", lambda route: route.abort())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "pc.html#play")
            page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
            page.click("#run-button")
            if page.locator("#pending-card").is_visible():
                page.click("#pending-choices button >> nth=0")
            assert page.locator("#debrief-card").is_visible()
            page.click('[data-key="who-teddy"]')
            assert page.locator("#who-name").inner_text() == "Teddy"
            assert page.evaluate("document.documentElement.scrollWidth") <= 1366 and errors == []
        finally:
            browser.close()
