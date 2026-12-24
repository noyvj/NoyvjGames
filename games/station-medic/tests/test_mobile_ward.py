"""R4-SMMO-4: the phone ward's gestures on the real page, each with its tap or keyboard way."""

import pytest

from browser_helpers import READY, open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect, sync_playwright  # noqa: E402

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


def _swipe(page, dx, dy=0, target="#bedside-name"):
    page.locator(target).evaluate("e => e.scrollIntoView({ block: 'center' })")
    box = page.locator(target).bounding_box()
    x, y = 180 - dx / 2, box["y"] + box["height"] / 2    # start and end inside the card (a mouse is not captured)
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + dx, y + dy, steps=5)
    page.mouse.up()


def _bed(page):
    return page.inner_text("#bed-count")


def _three_bed_shift(page):
    """Open the first shift with three or more patients."""
    page.click("#shifts-toggle-button")
    for button in page.locator(".shift-btn").all():
        if "3 patients" in button.get_attribute("aria-label") + button.inner_text():
            button.click()
            return
    raise AssertionError("no shift with three patients")


def test_swipe_buttons_and_arrows_move_between_beds(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        _three_bed_shift(page)
        n = page.locator("#patients .patient").count()
        assert n >= 3 and _bed(page) == "Bed 1 of %d" % n
        first = page.inner_text("#bedside-name")
        _swipe(page, -140)
        assert _bed(page) == "Bed 2 of %d" % n and page.inner_text("#bedside-name") != first
        _swipe(page, 140)
        assert _bed(page) == "Bed 1 of %d" % n
        _swipe(page, 30)                 # too short
        _swipe(page, 70, 140)            # a scroll, not a swipe
        assert _bed(page) == "Bed 1 of %d" % n
        page.click("#bed-next")
        assert _bed(page) == "Bed 2 of %d" % n
        page.focus("#bed-prev")
        page.keyboard.press("ArrowLeft")
        assert _bed(page) == "Bed 1 of %d" % n
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.page_errors == []
        browser.close()


def test_the_drawer_holds_scan_treat_and_care_and_has_tap_and_key_ways(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 640)
        treat = page.locator("[data-testid='station-medic-treat-0']")
        expect(treat).to_be_hidden()
        assert page.locator("#drawer-tab").bounding_box()["height"] >= 44
        page.click("#drawer-tab")
        assert treat.is_visible()
        box = page.locator("#bedside-actions").bounding_box()
        assert box["x"] == 0 and box["width"] == 320 and box["y"] > 640 * 0.3
        page.keyboard.press("Escape")
        expect(treat).to_be_hidden()
        # T opens it and lands on the first treatment
        page.keyboard.press("t")
        assert treat.is_visible() and page.evaluate("document.activeElement.dataset.testid") == "station-medic-treat-0"
        page.click("#drawer-close")
        expect(treat).to_be_hidden()
        # the sheet and the drawer never sit on top of each other
        page.click("#drawer-tab")
        page.evaluate("document.querySelector('#sheet-tab').click()")
        assert _open(page)
        expect(treat).to_be_hidden()
        page.click("#sheet-close-button")
        # treating the only patient settles them, puts the drawer away and says what happened on the patient's screen
        page.click("#drawer-tab")
        page.click("[data-testid='station-medic-treat-0']")
        page.wait_for_selector("#result-card:not([hidden])")
        assert page.get_attribute("#bedside-actions", "data-open") == "false"
        assert not page.locator("#drawer-tab").is_visible()
        assert page.inner_text("#bed-last") == page.inner_text("#action-line") != ""
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        # a wide window has no drawer: the buttons are back in the bedside
        page.click("#restore-button")
        page.click("#confirm-dialog-overlay button:has-text('Restore it')")
        page.set_viewport_size({"width": 1280, "height": 800})
        assert treat.is_visible() and not page.locator("#drawer-tab").is_visible() and not page.locator("#bed-pager").is_visible()
        assert page.page_errors == []
        browser.close()
