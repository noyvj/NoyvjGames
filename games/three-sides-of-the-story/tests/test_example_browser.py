"""A working example of a browser test: play a week with the keys and the mouse, save locally, reload and find it again.
Copy this file for a new one (see browser_helpers.py)."""

import pytest
from browser_helpers import open_game

playwright = pytest.importorskip("playwright.sync_api")


def test_a_week_compare_hint_and_reload(base):
    with playwright.sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            page.wait_for_selector("#choices button")
            page.get_by_test_id("three-sides-choice-1").click()
            for _ in range(13):
                page.keyboard.press("1")
            assert page.locator("#ending-card").is_visible()
            assert page.locator("#stat-endings").inner_text() == "1/12"
            page.get_by_test_id("three-sides-back").click()
            assert not page.locator("#ending-card").is_visible()
            assert page.locator("#stat-endings").inner_text() == "1/12", "an ending stays collected"
            page.get_by_test_id("three-sides-tab-dev").click()
            page.get_by_test_id("three-sides-choice-1").click()
            page.click("#compare-toggle-button")
            page.locator("[data-compare='reservoir-report']").click()
            assert page.locator("#stat-compared").inner_text() == "1/10"
            for _ in range(3):
                page.get_by_test_id("three-sides-hint").click()
            assert "choosing" in page.locator("#hint-answer").inner_text()
            page.locator("#log .card-open").first.click()
            assert page.locator("#log .card-text").first.is_visible()
            page.reload()
            page.wait_for_function("document.querySelector('#stat-compared').textContent === '1/10'", timeout=90000)
            assert page.locator("#stat-endings").inner_text() == "1/12"
            assert page.page_errors == []
        finally:
            browser.close()


def test_phone_and_desktop_have_no_sideways_scroll(base):
    with playwright.sync_playwright() as p:
        for name, width, height in (("index.html", 360, 740), ("index.html", 1440, 900), ("pc.html", 1440, 900), ("pc.html", 360, 740)):
            browser, page = open_game(p, base, width, height)
            try:
                page.goto(base + name + "#play")
                page.wait_for_function("document.querySelector('#choices button') !== null", timeout=90000)
                for _ in range(3):
                    page.locator("#choices button").first.click()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (name, width)
                assert page.page_errors == [], (name, width)
            finally:
                browser.close()
