"""The achievements panel, its toast and the Clause Drawer on the real page, plus the Start over question and the narrow screen."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")


def test_toast_panel_drawer_hints_and_reset(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.fill("#editor", "SELECT name FROM crew")
        page.click("#search-button")
        assert "Achievement unlocked: First Slip" in page.text_content("#toast")
        page.click("#achievements-toggle-button")
        assert page.locator("#achievements-list li").count() == 14 and page.locator("#achievements-list li.earned").count() == 1
        page.click("#drawer-toggle-button")
        assert page.locator("#drawer-list li").count() == 20 and page.locator("#drawer-list li.filled").count() == 2
        page.click("#index-toggle-button")
        assert page.locator("#index-tables details").count() == 7
        for _ in range(3):
            page.click("#hint-button")
        assert page.is_hidden("#hint-button")
        page.click("#use-button")
        assert page.input_value("#editor") == "SELECT name FROM crew"
        page.click("#settings-toggle-button")
        page.click("#reset-button")
        page.get_by_role("button", name="Erase them").click()
        assert page.text_content("#stat-filed").startswith("0/") and page.input_value("#editor") == ""
        assert not page.page_errors, page.page_errors
        browser.close()


def test_everything_fits_at_320_pixels_and_works_by_keyboard(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=320, height=640)
        for panel in ("index", "drawer", "achievements", "changelog", "settings", "info-page"):
            page.click("#%s-toggle-button" % panel)
        for summary in page.locator("#index-tables summary").all():
            summary.click()
        page.focus(".drawer >> nth=17")                                     # shelf 3, drawer 6, reached and pressed from the keyboard
        page.keyboard.press("Enter")
        assert page.text_content("#slip-heading") == "Newest arrivals"
        page.fill("#editor", "SELECT * FROM logs")
        page.press("#editor", "Control+Enter")
        assert page.locator("#result-wrap tbody tr").count() == 62
        widths = page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        assert widths[0] <= widths[1], widths
        page.click("#chips-button")
        page.fill("#editor", "")
        page.locator("#chips .chip", has_text="SELECT").click()
        page.locator("#chips .chip", has_text="name").click()
        page.locator("#chips .chip", has_text="FROM").click()
        page.locator("#chips .chip", has_text="visitors").click()
        assert " ".join(page.input_value("#editor").split()) == "SELECT name FROM visitors"
        assert not page.page_errors, page.page_errors
        browser.close()
