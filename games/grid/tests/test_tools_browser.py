"""Browser checks for the pieces the page's scripts draw: the supply chart and the Desktop tools."""
from playwright.sync_api import sync_playwright

from browser_helpers import READY, open_game

PLAY = """() => { for (let i = 0; i < 3; i++) for (const id of ['coal-build-button', 'solar-build-button', 'advance-round-button'])
  document.getElementById(id).click(); }"""


def open_desktop(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    return browser, page


def test_supply_chart_draws_history_forecast_and_what_if(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.evaluate(PLAY)
        page.wait_for_function("document.querySelectorAll('#supplychart-graphic polyline.sc-line--forecast').length === 2")
        assert page.locator("#supplychart-graphic circle").count() == 5
        page.evaluate("() => { const s = document.getElementById('supplychart-variance'); s.value = 40;"
                      " s.dispatchEvent(new Event('input')); }")
        assert page.locator("#supplychart-graphic polygon.sc-band").count() == 1
        assert "between" in page.locator("#supplychart-whatif-verdict").inner_text()
        assert "finish a run" in page.locator("#supplychart-lastrun").inner_text()
        assert page.page_errors == []
        browser.close()


def test_the_last_run_ghost_appears_after_a_run_is_finished(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.evaluate("""() => { for (let i = 0; i < 8; i++) for (const id of ['solar-build-button', 'advance-round-button'])
          document.getElementById(id).click(); document.getElementById('career-toggle-button').click();
          document.getElementById('career-finish-button').click();
          const ok = document.getElementById('confirm-dialog-confirm'); if (ok) ok.click(); }""")
        page.wait_for_timeout(500)
        assert "your last run" in page.locator("#supplychart-lastrun").inner_text()
        assert page.locator(".lastrun-column").count() == 6
        assert page.page_errors == []
        browser.close()


def test_hover_card_shows_the_price_after_the_next_build(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        page.hover("#solar-row .plant-row-top")
        card = page.locator("#pc-plant-card")
        assert card.is_visible() and "Price after next build" in card.inner_text() and "learning curve" in card.inner_text()
        page.keyboard.press("Escape")
        assert not card.is_visible()
        assert page.locator("#pc-menu-panel").is_hidden()
        assert page.page_errors == []
        browser.close()
