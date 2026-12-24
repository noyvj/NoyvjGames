"""R4-THMO-1: the phone's bottom tab bar (All, A, B, C, D) and the sideways swipe between regions.

Real browser at 320px; skipped when Playwright or Pyodide's CDN is unavailable. Nothing reaches the live backend."""

import pytest

from browser_helpers import open_game

pw = pytest.importorskip("playwright.sync_api")

# A sideways (or other) one-finger swipe across `selector`, as real touch events.
SWIPE = """([selector, dx, dy]) => {
  const el = document.querySelector(selector);
  const r = el.getBoundingClientRect();
  const x = Math.min(window.innerWidth - 60, Math.max(60, r.left + r.width / 2)) - dx / 2, y = r.top + 8;
  const make = (cx, cy) => new Touch({identifier: 1, target: el, clientX: cx, clientY: cy});
  const fire = (type, list, changed) => el.dispatchEvent(new TouchEvent(type, {bubbles: true, cancelable: true,
    touches: list, changedTouches: changed}));
  fire("touchstart", [make(x, y)], [make(x, y)]);
  fire("touchmove", [make(x + dx, y + dy)], [make(x + dx, y + dy)]);
  fire("touchend", [], [make(x + dx, y + dy)]);
}"""


def _phone(p, base, width=320):
    browser, page = open_game(p, base, width=width, height=700)
    page.close()
    context = browser.new_context(viewport={"width": width, "height": 700}, has_touch=True, service_workers="block")
    context.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = context.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function("window.pyodide && window.pyodide.globals.get('get_state') && window.ThawFocus", timeout=90000)
    page.wait_for_selector("#output-invest-button:not([disabled])")
    return browser, page


def _overflow(page):
    return page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def test_the_tab_bar_and_swipes_change_region(base):
    with pw.sync_playwright() as p:
        browser, page = _phone(p, base)
        bar = page.locator("#focus-mode-dots")
        assert bar.is_visible()
        box = bar.bounding_box()
        assert box["y"] + box["height"] <= 700 - 49  # above the ad bar, inside the screen
        assert box["y"] > 500
        for name in ("all", "a", "b", "c", "d"):
            tab = page.locator("#focus-dot-" + name).bounding_box()
            assert tab["width"] >= 44 and tab["height"] >= 44 and tab["x"] + tab["width"] <= 320

        page.click("#focus-dot-b")
        assert page.is_visible("#b-region-card") and not page.is_visible("#c-region-card")
        page.click("#focus-dot-d")
        assert page.is_visible("#worst-case-toggle-button") and not page.is_visible("#status")
        assert page.is_hidden("#worst-case-panel")  # choosing the tab does not reveal Region D
        page.locator("#focus-dot-d").press("ArrowLeft")
        assert page.evaluate("ThawFocus.get()") == "c"

        page.click("#focus-dot-a")
        page.evaluate(SWIPE, ["#game", -150, 0])
        assert page.evaluate("ThawFocus.get()") == "b"
        page.evaluate(SWIPE, ["#game", 150, 0])
        assert page.evaluate("ThawFocus.get()") == "a"
        page.evaluate(SWIPE, ["#game", -40, 0])     # too short
        page.evaluate(SWIPE, ["#game", -100, 90])   # mostly vertical: a scroll
        assert page.evaluate("ThawFocus.get()") == "a"
        assert _overflow(page) <= 1
        assert not page.page_errors, page.page_errors
        browser.close()


def test_no_tab_bar_on_a_wide_screen(base):
    with pw.sync_playwright() as p:
        browser, page = open_game(p, base, width=1280, height=800)
        assert not page.is_visible("#focus-mode-dots")
        assert not page.page_errors, page.page_errors
        browser.close()
