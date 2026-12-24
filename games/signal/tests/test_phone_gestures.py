"""Phone layout gestures: hold to mark (R4-SIMO-3) and the swipeable Today / Archive / Practice tabs (R4-SIMO-7)."""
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
    cell.evaluate("n => n.scrollIntoView({block: 'center'})")   # clear of the docked answer buttons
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


def _swipe(page, selector, dx):
    page.evaluate("s => document.querySelector(s).scrollIntoView({block: 'center'})", selector)
    box = page.locator(selector).bounding_box()
    cdp = page.context.new_cdp_session(page)
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    for i in range(1, 6):
        cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x + dx * i / 5, "y": y}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(400)


def _tab(page):
    return page.evaluate("document.body.getAttribute('data-phone-tab')")


def test_swiping_and_tapping_move_between_the_three_tabs(base):
    with sync_playwright() as p:
        browser, page = _open_phone(p, base)
        assert _tab(page) == "today"
        _swipe(page, "#message-line", -150)
        assert _tab(page) == "archive" and page.locator("#calendar-grid").is_visible()
        assert not page.locator("#board").is_visible()
        _swipe(page, "#cal-title", -150)
        assert _tab(page) == "practice" and page.locator("#practice-controls").is_visible()
        page.wait_for_function("window.SignalPage.view.session.type === 'practice'")
        assert not page.locator("#calendar-grid").is_visible()
        _swipe(page, "#message-line", 150)
        assert _tab(page) == "archive"
        page.tap('[data-phone-tab-button="today"]')
        page.wait_for_function("window.SignalPage.view.session.type === 'daily'")
        assert _tab(page) == "today" and page.locator("#board").is_visible()
        _swipe(page, "#board .cell[data-r='4'][data-c='4']", -130)   # a swipe over the board does not ping
        assert _tab(page) == "archive" and _state(page)[0] == 0
        page.locator("#calendar-grid .cal-chip:not([disabled])").first.tap()
        page.wait_for_function("window.SignalPage.view.session.type !== 'practice'")
        assert page.locator("#board").is_visible()
        page.focus('[data-phone-tab-button="archive"]')
        page.keyboard.press("ArrowRight")
        assert _tab(page) == "practice"
        page.wait_for_timeout(300)   # the slide has finished
        assert page.evaluate("document.documentElement.scrollWidth") <= 360
        assert page.page_errors == []
        browser.close()


def test_wide_screens_keep_the_old_layout(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.wait_for_function("window.SignalPage.engineReady")
        assert not page.locator("#phone-tabs").is_visible() and _tab(page) is None
        assert page.page_errors == []
        browser.close()
