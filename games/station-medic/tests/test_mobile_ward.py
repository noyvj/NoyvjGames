"""R4-SMMO-4: the phone ward's gestures on the real page, each with its tap or keyboard way."""

import pytest

from browser_helpers import READY, open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

# a finger pulled from (x, y0) down to (x, y1) on an element, as real TouchEvents
TOUCH = """([sel, x0, y0, x1, y1]) => {
  const el = document.querySelector(sel);
  const at = (x, y) => new Touch({ identifier: 1, target: el, clientX: x, clientY: y });
  const fire = (type, x, y) => el.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true,
    touches: type === "touchend" ? [] : [at(x, y)], changedTouches: [at(x, y)] }));
  fire("touchstart", x0, y0); fire("touchmove", x1, y1); fire("touchend", x1, y1);
}"""


def _open(page):
    return page.get_attribute("#sheet-panel", "data-open") == "true"


def test_pulling_down_opens_the_sheet_and_the_strip_is_also_a_button(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        assert not _open(page)
        page.locator("#sheet-pull").evaluate("e => e.scrollIntoView({ block: 'center' })")
        box = page.locator("#sheet-pull").bounding_box()
        assert box["height"] >= 44
        # a short or sideways drag does nothing
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 90, y + 40, steps=4)
        page.mouse.up()
        assert not _open(page)
        # pulling the strip down opens it
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x, y + 130, steps=6)
        page.mouse.up()
        assert _open(page)
        page.keyboard.press("Escape")
        assert not _open(page)
        # the keyboard way: the strip is a button
        page.focus("#sheet-pull")
        page.keyboard.press("Enter")
        assert _open(page)
        page.click("#sheet-close-button")
        assert page.page_errors == []
        browser.close()


def test_a_pull_from_the_top_of_the_page_opens_it_only_when_at_the_top(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 360, "height": 740}, has_touch=True, service_workers="block")
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base + "index.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.evaluate("window.scrollTo(0, 300)")
        page.evaluate(TOUCH, ["#shift-intro", 180, 100, 185, 300])
        assert not _open(page)
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate(TOUCH, ["h1", 180, 40, 190, 70])
        assert not _open(page)
        page.evaluate(TOUCH, ["h1", 180, 40, 188, 240])
        assert _open(page)
        assert errors == []
        browser.close()
