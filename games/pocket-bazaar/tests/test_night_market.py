"""R4-PBMO-10: the lantern-lit night market theme on the phone layout."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

BG = "() => getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()"
PIECE = "() => document.querySelector('.cell .good').getBoundingClientRect().width"
STOCK = "() => { const A = window.PocketBazaarApp; A.send({action: 'start_day'}); A.send({action: 'crate', family: A.view.crates[0].family}); }"


def test_night_market_darkens_enlarges_and_stays_after_reload(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        page.evaluate("() => window.NoyvjTheme.set('light')")
        page.evaluate(STOCK)
        page.wait_for_selector(".cell .good")
        light, small = page.evaluate(BG), page.evaluate(PIECE)
        page.locator("#settings-toggle-button").click()
        page.locator("#night-market-checkbox").check()
        assert page.evaluate(BG) == "#0c0809" != light
        assert page.evaluate(PIECE) > small
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        page.reload()
        page.wait_for_function("document.documentElement.getAttribute('data-night-market') === 'true'")
        page.set_viewport_size({"width": 1280, "height": 800})        # phones only
        assert page.evaluate(BG) != "#0c0809"
        assert page.page_errors == []
        browser.close()
