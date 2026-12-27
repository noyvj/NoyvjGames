"""QA-2 browser checks for bugs found by playing the page."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py


def test_renaming_a_cursor_spot_survives_the_spot_bar_redrawing(base):
    """Redrawing the bar while its name box had focus fired the box's blur, which redrew again mid-redraw and threw."""
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1440, "height": 900}, service_workers="block")
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "replaceChildren" in m.text else None)
        page.goto(base + "pc.html#play")
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        page.wait_for_selector(".desk-spot-edit")
        page.evaluate("document.querySelector('#plot-3').focus()")
        page.keyboard.press("Control+1")
        page.wait_for_selector(".desk-spot input")
        page.fill(".desk-spot input", "Ridge")
        page.evaluate("pyodide.runPython('reset_session(grid_size=\"small\")')")
        page.wait_for_selector(".desk-spot input", state="detached")  # the spot belongs to the other grid width
        assert not errors
        page.evaluate("document.querySelector('#plot-1').focus()")
        page.keyboard.press("Control+2")
        page.fill(".desk-spot input", "Ridge")
        page.keyboard.press("Enter")
        page.wait_for_selector(".desk-spot-go >> text=Ridge")
        assert not errors
        browser.close()
