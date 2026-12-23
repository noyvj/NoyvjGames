"""The Cargo Manifest in the real page: open it, pick a bay from the ship, and check a phone width has no sideways scroll."""
import pytest
import bays
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

OVERFLOW = "document.documentElement.scrollWidth > document.documentElement.clientWidth"


def test_picking_a_bay_from_the_ship_cutaway_opens_it(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#bays-toggle-button")
        assert page.is_visible("#manifest-holder") and page.inner_text("#manifest-summary") == "0 of %d bays delivered, 0 par medals." % len(bays.ALL_BAYS)
        page.click('.zg-node[data-id="dock-lane"]')
        assert page.text_content("#bay-heading") == "Dock Lane"
        page.focus('.zg-node[data-id="short-haul"]')
        page.keyboard.press("Enter")
        assert page.text_content("#bay-heading") == "Short Haul"
        assert page.page_errors == []
        browser.close()


def test_the_phone_layout_has_no_horizontal_scroll_in_the_biggest_bay_and_the_open_manifest(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.click("#bays-toggle-button")
        assert not page.evaluate(OVERFLOW)
        biggest = max(bays.ALL_BAYS, key=lambda b: (b.w * b.h, b.cells))
        page.click('.bay-btn[data-id="%s"]' % biggest.id)
        assert page.text_content("#bay-heading") == biggest.name and not page.evaluate(OVERFLOW)
        box = page.locator(".thrust-btn").first.bounding_box()
        assert box["height"] >= 44 and box["width"] >= 44
        assert page.page_errors == []
        browser.close()
