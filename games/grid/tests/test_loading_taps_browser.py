"""QA-2 regression: on a phone, the "what do these numbers mean" sheet can be used before the game engine has loaded."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_gauge_sheet_works_while_the_engine_is_still_loading(base):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": 360, "height": 740}, service_workers="block")
        context.route("**/pyodide/**", lambda route: route.abort())  # the engine never arrives
        context.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "index.html#play")
        page.wait_for_selector("#m-gauge-help", state="attached")
        page.evaluate("document.getElementById('m-gauge-help').click()")
        page.evaluate("document.querySelector('[data-gauge=\"gap\"]').click()")
        assert page.locator("text=Still loading. Try again in a moment.").count() == 1
        assert not [error for error in errors if "rounds" in error]
        browser.close()
