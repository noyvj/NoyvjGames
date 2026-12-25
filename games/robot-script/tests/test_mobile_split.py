"""R4-RSMO-3: an upright phone splits the screen into the room and the list with a divider."""

from pathlib import Path

import pytest
from browser_helpers import open_game

GAME_DIR = Path(__file__).resolve().parent.parent
HTML = (GAME_DIR / "index.html").read_text(encoding="utf-8")


def test_the_split_script_is_loaded_after_the_zoom():
    assert HTML.index('src="zoom.js"') < HTML.index('src="split.js"')


def _share(page):
    return int(page.get_attribute("#split-divider", "aria-valuenow"))


def test_the_divider_moves_by_drag_keys_and_taps_and_the_page_is_restored(base):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        try:
            assert page.evaluate("document.querySelector('#program').previousElementSibling.id") == "routine-tabs"
            assert page.evaluate("!!document.querySelector('#room-panel #program')")
            start = _share(page)
            height = page.locator("#room-holder").bounding_box()["height"]
            page.focus("#split-divider")
            page.keyboard.press("ArrowDown")
            assert _share(page) == start + 5
            assert page.locator("#room-holder").bounding_box()["height"] > height
            page.keyboard.press("Enter")
            assert page.inner_text("#run-line") == ""           # Enter on the divider does not run the list
            page.click("#split-list-button")
            assert _share(page) == start - 5
            page.locator("#split-divider").scroll_into_view_if_needed()
            box = page.locator("#split-divider").bounding_box()
            x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x, y + 60)
            page.mouse.up()
            assert _share(page) > start - 5
            assert page.evaluate("Number(localStorage.getItem('robot-script:split'))") == _share(page)
            assert page.evaluate("document.documentElement.scrollWidth") <= 320
            page.set_viewport_size({"width": 1280, "height": 800})
            page.wait_for_function("!document.querySelector('#split-bar')")
            assert page.evaluate("!!document.querySelector('#editor-panel #program')")
            assert page.page_errors == []
        finally:
            browser.close()
