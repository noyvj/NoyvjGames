"""LA-13 / R4-CA-4: the Boreal Forest opens on the real page and its tiles and Clear button work."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_boreal_forest_opens_and_a_plot_can_be_cleared(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.wait_for_function("document.querySelector('#clear-button').textContent !== 'Loading...'")
        page.evaluate("window.pyodide.runPython('runstate.plots[0].value = 10000.0')")
        page.wait_for_selector("#boreal-section:not([hidden])")
        assert "wildfire" in page.inner_text("#boreal-cause")
        page.wait_for_function("document.querySelector('#boreal-plot-0').getAttribute('aria-label').indexOf('value 0.0') < 0")
        page.click("#boreal-plot-0")
        page.wait_for_selector("#boreal-plot-0.plot-selected")
        page.click("#boreal-clear-button")
        page.wait_for_selector("#boreal-plot-0.plot-bare")
        assert page.inner_text("#boreal-stats").startswith("Harvested income: ")
        assert page.page_errors == []
        browser.close()
