"""Browser checks for the phone layout (320px wide, touch)."""
from playwright.sync_api import sync_playwright

from browser_helpers import open_game


def open_phone(p, base):
    browser, page = open_game(p, base, 320, 640)
    return browser, page


def click(page, element_id):
    page.evaluate("id => document.getElementById(id).click()", element_id)


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def test_top_strip_shows_round_funds_and_gap_and_turns_bold_when_short(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        strip = page.locator("#m-strip")
        assert strip.is_visible() and "Round 1" in strip.inner_text() and "Short 100" in strip.inner_text()
        assert "m-strip--short" in strip.get_attribute("class")
        assert page.locator("#mobile-hud-bar").count() == 0
        for _ in range(5):
            click(page, "coal-build-button")
        assert "Next round short 10" in strip.inner_text() or "Spare" in strip.inner_text()
        assert "m-strip--short" not in strip.get_attribute("class")
        assert no_sideways_scroll(page) and page.page_errors == []
        browser.close()
