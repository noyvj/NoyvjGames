"""R4-HEPC browser test: the Desktop farm paddocks, gauge card, unchecked farm, docked report card, planner, history
table and Settings controls, on one Pyodide boot."""
import pytest
from browser_helpers import open_game  # noqa: F401  the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

GONE = "document.querySelectorAll('#opening-screen, #tutorial-card').forEach(n => n.remove())"


def test_desktop_extra_views(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function("!!(window.pyodide && window.pyodide.globals.get('desk_paddocks'))", timeout=90000)
        page.wait_for_function("document.querySelector('.desk-paddock-name').textContent !== ''")
        page.evaluate(GONE)

        page.locator("[data-paddock=herd]").click()
        assert page.inner_text("#herd-display") == "Herd size: 0"  # nothing is bought before the confirmation
        page.locator("#confirm-dialog-confirm").click()
        assert page.inner_text("#herd-display") == "Herd size: 1"
        page.evaluate("document.getElementById('advance-round-button').click()")

        page.locator(".pc-readout.desk-gauge").first.focus()
        assert "Moved it most" in page.inner_text("#desk-card")
        page.keyboard.press("Escape")

        page.locator("#desk-compare-button").click()
        page.locator("#desk-split").focus()
        page.keyboard.press("ArrowRight")
        assert page.get_attribute("#desk-split", "aria-valuenow") == "55"
        assert "Unchecked" in page.inner_text(".desk-ghost-figures")
        page.locator("#desk-compare-button").click()

        page.evaluate("document.getElementById('report-card-toggle-button').click()")
        page.locator("#desk-dock-button").click()
        assert "your score" in page.inner_text("#desk-dock")
        page.locator("#desk-dock button", has_text="Undock").click()

        page.evaluate("document.getElementById('desk-plan-panel-button').click()")
        page.fill('input[aria-label="Grow Herd, this round"]', "1")
        page.locator("#desk-plan-panel button", has_text="Commit").click()
        page.locator("#confirm-dialog-confirm").click()
        assert page.inner_text("#herd-display") == "Herd size: 2"
        page.evaluate("document.getElementById('desk-plan-panel-button').click()")

        page.evaluate("document.getElementById('desk-history-panel-button').click()")
        page.locator("#desk-history-panel tbody tr", has_text="Grow Herd").first.click()
        assert "herd" in page.inner_text(".desk-replay")
        page.evaluate("document.getElementById('desk-history-panel-button').click()")

        page.evaluate("document.getElementById('settings-toggle-button').click()")
        page.locator("#desk-scale-slider").focus()
        page.keyboard.press("ArrowRight")
        page.locator("#desk-outlines-checkbox").check()
        assert page.evaluate("document.documentElement.className").count("desk-") == 2
        page.set_viewport_size({"width": 1920, "height": 1080})
        page.wait_for_function("!!document.querySelector('#desk-live polyline')")
        assert errors == []
        browser.close()
