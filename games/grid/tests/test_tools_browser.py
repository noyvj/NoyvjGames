"""Browser checks for the pieces the page's scripts draw: the supply chart and the Desktop tools."""
from playwright.sync_api import sync_playwright

from browser_helpers import open_game

PLAY = """() => { for (let i = 0; i < 3; i++) for (const id of ['coal-build-button', 'solar-build-button', 'advance-round-button'])
  document.getElementById(id).click(); }"""


def test_supply_chart_draws_history_forecast_and_what_if(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.evaluate(PLAY)
        page.wait_for_function("document.querySelectorAll('#supplychart-graphic polyline.sc-line--forecast').length === 2")
        assert page.locator("#supplychart-graphic circle").count() == 5
        page.evaluate("() => { const s = document.getElementById('supplychart-variance'); s.value = 40;"
                      " s.dispatchEvent(new Event('input')); }")
        assert page.locator("#supplychart-graphic polygon.sc-band").count() == 1
        assert "between" in page.locator("#supplychart-whatif-verdict").inner_text()
        assert page.page_errors == []
        browser.close()
