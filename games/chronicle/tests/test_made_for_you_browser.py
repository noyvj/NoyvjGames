"""R4-CLP: the "made for you" features in a real page, at a phone width and a desktop width."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")

SIZES = [(320, 720), (1280, 800)]


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")


@pytest.mark.parametrize("width,height", SIZES)
def test_progress_line_and_checklist(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        assert page.inner_text("#understood-line").startswith("Things I understand: 0")
        page.click("#checklist-toggle-button")
        assert "0 of " in page.inner_text("#checklist-body")
        page.click("#checklist-body summary >> nth=0")
        assert page.locator("#checklist-body .note-list li >> visible=true").count() >= 5
        assert no_sideways_scroll(page)
        assert page.page_errors == []
        browser.close()
