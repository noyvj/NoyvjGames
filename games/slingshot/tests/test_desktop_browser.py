"""The Desktop boot in a real browser: it boots with no script errors at 1440x900, the chart fills the stage, the side column holds the plan and goals,
the page itself does not scroll, a mission can be played from the side column and the windows open from the icons."""
import pytest
from browser_helpers import READY  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def _open(p, base, width=1440, height=900):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_the_desktop_boot_fills_the_window_plays_a_mission_and_opens_its_windows(base):
    with sync_playwright() as p:
        browser, page = _open(p, base)
        page.wait_for_selector("#pc-stage #chart")
        box = page.locator("#chart").bounding_box()
        assert box["width"] > 450 and box["height"] > 450, box           # the chart takes the stage, not a thumbnail
        assert page.locator("#pc-side #plan-panel").count() == 1 and page.locator("#pc-side #goals").count() == 1
        assert page.evaluate("document.documentElement.scrollHeight <= window.innerHeight + 1 && document.documentElement.scrollWidth <= window.innerWidth + 1")
        page.click("#hint-button")
        page.click("#hint-button")
        page.click("#hint-button")
        page.click("#confirm-dialog-box button:has-text('Show it')")
        page.click("#hint-use-button")
        page.click("#fly-button")
        page.wait_for_function("document.querySelector('#stat-done').innerText === '1/36'", timeout=30000)
        page.click("button.pc-icon-button[aria-label^='Achievements']")
        page.wait_for_selector("#achievements-panel", state="visible")
        assert page.inner_text("#achievements-count") == "2 of 14 achievements earned."
        page.keyboard.press("Escape")
        page.click("button.pc-icon-button[aria-label^='Moon Atlas']")
        page.wait_for_selector("#atlas-cards details")
        assert page.page_errors == []
        browser.close()
