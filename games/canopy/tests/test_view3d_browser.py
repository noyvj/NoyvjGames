"""The 3D view turns with keys and buttons, and a tap on it selects a plot."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_turning_and_tapping(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.wait_for_function("window.CanopyGrove !== undefined")
        page.click("#grove-toggle-button")
        page.click("#grove-open-view3d")
        canvas = ".forest-3d"
        page.wait_for_selector(canvas)
        painted = "c => c.getContext('2d').getImageData(c.width / 2, c.height / 2 + 30, 1, 1).data[3]"
        assert page.eval_on_selector(canvas, painted) > 0
        page.focus(canvas)
        page.keyboard.press("ArrowRight")
        assert page.get_attribute(canvas, "data-turn") == "0.80"
        page.click("#v3-left")
        assert page.get_attribute(canvas, "data-turn") == "0.50"
        page.click(canvas)
        assert page.evaluate("window.pyodide.globals.get('view3d_json')()").find('"selected": null') == -1
        assert page.page_errors == []
        browser.close()
