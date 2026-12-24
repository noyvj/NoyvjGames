"""The Desktop page's R4-TIPC views in a real browser (pc.html)."""
import pytest
from browser_helpers import READY

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_pc(p, base, width=1280, height=800):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_function("window.TideViews && window.TideViews.data")
    return browser, page


def test_the_harbour_map_places_with_a_click_and_with_the_keyboard(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.click("#coastline-tile-2-3")  # Look spends nothing
        assert page.evaluate("window.TideViews.data.owned") == 0
        page.click("#tide-tool-wall")
        page.click("#coastline-tile-2-3")
        assert page.evaluate("window.TideViews.data.units") == [[3, "wall"]]
        page.hover("#coastline-tile-1-5")
        assert "Stretch F" in page.inner_text("#tide-map-info")
        page.click("#tide-tool-wetland")
        page.focus("#tide-stretch-0")
        page.keyboard.press("Enter")
        assert page.evaluate("window.TideViews.data.units") == [[3, "wall"], [0, "wetland"]]
        assert page.locator(".tide-unit").count() == 2
        assert page.page_errors == []
        browser.close()
