"""Phone layout gestures: hold to mark (R4-SIMO-3)."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CELL = "#board .cell[data-r='{}'][data-c='{}']"


def _open_phone(p, base, width=360, height=740):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True,
                              service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function("window.SignalPage && window.SignalPage.engineReady", timeout=90000)
    return browser, page


def _hold(page, r, c, ms=650):
    """A real finger held still on a tile, through Chrome's own touch input."""
    cell = page.locator(CELL.format(r, c))
    cell.scroll_into_view_if_needed()
    box = cell.bounding_box()
    cdp = page.context.new_cdp_session(page)
    point = {"x": box["x"] + box["width"] / 2, "y": box["y"] + box["height"] / 2}
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [point]})
    page.wait_for_timeout(ms)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(250)


def _state(page):
    return page.evaluate("[window.SignalPage.view.pings.length, window.SignalPage.view.marks.map(m => m.join(','))]")


def test_with_the_option_on_a_hold_marks_and_a_tap_pings(base):
    with sync_playwright() as p:
        browser, page = _open_phone(p, base)
        page.evaluate("localStorage.setItem('signal-hold-mark', 'on')")
        _hold(page, 3, 3)
        assert _state(page) == [0, ["3,3"]]                 # marked once, not pinged
        assert not page.locator("#radial-menu").is_visible()
        _hold(page, 3, 3)
        assert _state(page) == [0, []]
        page.tap(CELL.format(4, 4))
        page.wait_for_function("window.SignalPage.view.pings.length === 1")
        assert page.page_errors == []
        browser.close()


def test_the_option_is_off_by_default_and_set_in_settings(base):
    with sync_playwright() as p:
        browser, page = _open_phone(p, base)
        _hold(page, 3, 3)
        assert page.locator("#radial-menu").is_visible()     # the old long-press menu
        page.tap("h1")
        page.tap("#settings-toggle-button")
        page.check("#hold-mark-checkbox")
        assert page.evaluate("localStorage.getItem('signal-hold-mark')") == "on"
        assert page.page_errors == []
        browser.close()
