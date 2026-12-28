"""R4-LHMO-7: an upright phone shows the rock on top and the panels in a bottom sheet."""

import pytest
from browser_helpers import open_game


def test_the_sheet_holds_the_panels_and_takes_taps_keys_and_drags(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        try:
            page.evaluate("var b = document.getElementById('content-note-ok'); if (b && b.offsetParent) b.click(); window.dispatchEvent(new Event('resize'))")
            assert page.get_attribute("html", "data-sheet") == "half"
            assert page.evaluate("getComputedStyle(document.querySelector('.play-side')).position") == "fixed"
            assert page.evaluate("document.getElementById('night-controls').parentNode.id") == "night-panel"
            assert page.evaluate("document.getElementById('scene').getAttribute('viewBox')") != "0 0 900 420"
            page.focus("#sheet-handle")
            page.keyboard.press("ArrowDown")
            assert page.get_attribute("html", "data-sheet") == "peek"
            low = page.locator("#scene").bounding_box()
            assert low["height"] > low["width"] * 0.75                      # a tall view of the rock
            page.click("#sheet-handle")
            assert page.get_attribute("html", "data-sheet") == "half"
            box = page.locator("#sheet-handle").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + 10
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x, y - 90)
            page.mouse.up()
            assert page.get_attribute("html", "data-sheet") == "full"
            assert page.evaluate("document.documentElement.scrollWidth") <= 320
            page.set_viewport_size({"width": 1280, "height": 800})
            page.wait_for_function("!document.documentElement.hasAttribute('data-sheet')")
            assert page.evaluate("document.getElementById('scene').getAttribute('viewBox')") == "0 0 900 420"
            assert not page.query_selector("#sheet-handle")
            assert page.evaluate("document.documentElement.scrollWidth") <= 1280
            assert page.page_errors == []
        finally:
            browser.close()


def test_unticking_the_tall_view_gives_the_long_page_back(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        try:
            page.evaluate("document.getElementById('phone-view-checkbox').click()")
            assert page.get_attribute("html", "data-sheet") is None
            page.wait_for_function("document.getElementById('night-controls').classList.contains('mobile-docked')")
            page.evaluate("document.getElementById('phone-view-checkbox').click()")
            assert page.get_attribute("html", "data-sheet") == "half"
            assert page.evaluate("document.getElementById('night-controls').parentNode.id") == "night-panel"
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_summary_strip_opens_the_full_report_and_closes_again(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        try:
            page.evaluate("var b = document.getElementById('content-note-ok'); if (b && b.offsetParent) b.click()")
            assert "Night 1" in page.inner_text("#night-strip")
            assert "Oil" in page.inner_text("#night-strip") and "Repair" in page.inner_text("#night-strip")
            assert not page.locator("#hud").is_visible()
            page.focus("#night-strip")
            page.keyboard.press("Enter")
            assert page.get_attribute("html", "data-sheet") == "full"
            assert page.get_attribute("#night-strip", "aria-expanded") == "true"
            assert page.locator("#hud").is_visible() and page.locator("#goals-panel").is_visible()
            page.evaluate("document.getElementById('night-strip').click()")
            assert page.get_attribute("html", "data-sheet") == "half"
            assert not page.locator("#hud").is_visible()
            page.set_viewport_size({"width": 1280, "height": 800})
            page.wait_for_function("!document.querySelector('#night-strip')")
            assert page.locator("#hud").is_visible()
            assert page.evaluate("document.querySelector('.play-main > #hud') !== null")
            assert page.page_errors == []
        finally:
            browser.close()


def test_the_shared_next_up_chip_and_goals_do_not_squeeze_the_rock(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        try:
            page.evaluate("var b = document.getElementById('content-note-ok'); if (b && b.offsetParent) b.click()")
            # both arrive after the game is ready, so wait for them before measuring
            page.wait_for_selector("#next-up-chip", state="attached")
            page.wait_for_selector(".noyvj-pw-goals", state="attached")
            page.wait_for_function("document.querySelectorAll('#strip-report > #next-up-chip, #strip-report > .noyvj-pw-goals').length === 2")
            page.focus("#sheet-handle")
            page.keyboard.press("ArrowDown")
            low = page.locator("#scene").bounding_box()
            assert low["height"] > low["width"] * 0.75
            assert low["y"] + low["height"] <= page.locator("#sheet-handle").bounding_box()["y"]
            page.click("#night-strip")
            assert page.locator("#next-up-chip").is_visible() or page.locator(".noyvj-pw-goals[open]").is_visible()
            assert page.locator(".noyvj-pw-goals").is_visible()
            page.set_viewport_size({"width": 1280, "height": 800})
            page.wait_for_function("!document.querySelector('#strip-report')")
            assert page.locator(".noyvj-pw-goals").is_visible()
            assert page.evaluate("document.querySelector('#game > .noyvj-pw-goals') !== null")
            assert page.evaluate("document.querySelector('#game > #next-up-chip') !== null")
            assert page.page_errors == []
        finally:
            browser.close()
