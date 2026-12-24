"""R4-PBMO-8: double-tap gestures on the phone layout."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

# Open a day and put on cell 3 a good that the first customer's order asks for.
STOCK = """() => { const A = window.PocketBazaarApp; A.send({action: 'start_day'});
  window.pyodide.runPython("c = stall.day.window()[0]; f, t, d = c.items[0]; stall.day.board.cells[3] = (f, t)");
  A.send({action: 'open'}); }"""
JS = "k => window.PocketBazaarApp[k]"


def _served(page):
    return page.evaluate("() => window.PocketBazaarApp.view.board.cells[3] === null")


def test_double_tap_keeps_a_piece_up_and_double_tap_on_a_customer_hands_over(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        page.evaluate(STOCK)
        cell = page.locator("[data-cell='3']")
        cell.dblclick()
        assert page.evaluate(JS, "selected") == 3
        page.wait_for_timeout(500)
        cell.click()                                                  # a single tap still puts it down
        assert page.evaluate(JS, "selected") is None
        page.locator("[data-testid=pocket-bazaar-customer-0]").dblclick()
        assert _served(page)
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()


def test_the_wide_layout_keeps_single_clicks_only(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate(STOCK)
        page.locator("[data-testid=pocket-bazaar-customer-0]").dblclick()
        assert not _served(page)
        browser.close()
