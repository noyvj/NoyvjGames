"""The phone layout's chart table (R4-DEMO-2 onward), driven in a real browser with real touch events."""
import pytest
from browser_helpers import READY  # noqa: F401  (the `base` fixture comes from conftest.py)

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_phone(p, base, width=375, height=740, view=None):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=True, is_mobile=True, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    if view:
        ctx.add_init_script("localStorage.setItem('dead-reckoning:phone-view', '%s')" % view)
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#chart-holder svg", state="attached")
    return browser, page


def touch(page, cdp, kind, points):
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(points)]})
    page.wait_for_timeout(30)


def middle(page):
    page.eval_on_selector("#chart-holder", "n => n.scrollIntoView({block: 'center'})")
    box = page.locator("#chart-holder").bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def test_pinching_zooms_and_dragging_pans_the_chart(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, view="page")
        cdp = page.context.new_cdp_session(page)
        whole = page.get_attribute("#dr-chart", "viewBox")
        x, y = middle(page)
        touch(page, cdp, "touchStart", [(x - 30, y), (x + 30, y)])
        for d in (50, 80, 110):
            touch(page, cdp, "touchMove", [(x - d, y), (x + d, y)])
        touch(page, cdp, "touchEnd", [])
        zoomed = page.get_attribute("#dr-chart", "viewBox")
        assert zoomed != whole and float(zoomed.split()[2]) < 300
        touch(page, cdp, "touchStart", [(x, y)])
        for step in (20, 45, 70):
            touch(page, cdp, "touchMove", [(x + step, y)])
        touch(page, cdp, "touchEnd", [])
        assert page.get_attribute("#dr-chart", "viewBox") != zoomed
        assert page.text_content("#ruler-readout") == "No point marked."
        page.click("#chart-tools [data-view=centre]")
        assert page.get_attribute("#dr-chart", "viewBox") == whole
        assert page.page_errors == []
        browser.close()


def test_a_long_press_drops_a_fix_mark_and_the_button_does_it_with_a_tap(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, view="page")
        cdp = page.context.new_cdp_session(page)
        x, y = middle(page)
        touch(page, cdp, "touchStart", [(x, y)])
        page.wait_for_timeout(800)
        touch(page, cdp, "touchEnd", [])
        assert page.locator(".dr-pencil-cross").count() == 1
        assert page.text_content("#ruler-readout") == "No point marked."       # the press was not also a tap
        page.tap("#fix-mark-button")
        page.touchscreen.tap(x + 40, y)
        assert page.locator(".dr-pencil-cross").count() == 2
        page.tap("#clear-marks-button")
        assert page.locator(".dr-pencil-cross").count() == 0
        page.touchscreen.tap(x, y)
        page.wait_for_function("document.querySelector('#ruler-readout').textContent !== 'No point marked.'")
        assert page.page_errors == []
        browser.close()
