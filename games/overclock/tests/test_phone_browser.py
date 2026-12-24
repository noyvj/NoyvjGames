"""The phone layout: touch swaps, the portrait fight screen, the sheet, lock-in, the slide control and the settings."""

from browser_helpers import READY, open_game
from playwright.sync_api import sync_playwright


def open_phone(p, base, width=390, height=844):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    ctx.add_init_script("window.__buzz = []; navigator.vibrate = function (pattern) { window.__buzz.push(pattern); return true; };")
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def engage(page):
    page.tap('[data-sector="s01"]')
    page.tap("#engage-button")


def centre(page, selector):
    box = page.locator(selector).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def touch(page, points, hold=0):
    """A finger that goes down at the first point, moves through the rest and lifts (optionally after holding still)."""
    client = page.context.new_cdp_session(page)
    x, y = points[0]
    client.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
    if hold:
        page.wait_for_timeout(hold)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        for step in range(1, 9):
            client.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": ax + (bx - ax) * step / 8, "y": ay + (by - ay) * step / 8}]})
    client.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    page.wait_for_timeout(100)


def ring(page):
    return page.evaluate("[...document.querySelectorAll('#ring .slot')].map(s => s.dataset.module)")


def test_swap_by_tapping_or_by_dragging(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        try:
            engage(page)
            page.tap('#ring [data-slot="0"]')
            page.tap('#ring [data-slot="1"]')
            assert ring(page)[:2] == ["shield", "laser"]
            page.locator("#ring").scroll_into_view_if_needed()
            touch(page, [centre(page, '#ring [data-slot="0"]'), centre(page, '#ring [data-slot="1"]')])
            assert ring(page)[:2] == ["laser", "shield"]
            assert page.page_errors == []
        finally:
            browser.close()
