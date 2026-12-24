"""The phone ring tools in a real browser (index.html at phone sizes, with touch)."""
import pytest
from browser_helpers import READY

sync_api = pytest.importorskip("playwright.sync_api")


def open_phone(p, base, width=360, height=740, tab="Invest"):
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block", has_touch=True, is_mobile=True)
    ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = ctx.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "index.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#loop-ring-view", state="attached")
    page.evaluate("document.querySelectorAll('#tutorial-overlay').forEach((n) => n.remove())")
    if width <= 640 and tab:
        page.click("#loop-dock >> text=" + tab)
    return browser, page


def test_tapping_a_node_opens_a_sheet_with_one_slider_and_only_buy_spends(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.tap("#loop-ring-node-recycle")
        page.wait_for_selector("#loop-sheet:visible")
        assert page.locator("#loop-sheet input[type=range]").count() == 1
        page.locator("#loop-sheet-slider").fill("100")
        assert "0 repair, 0 reuse, 10 recycle" in page.inner_text(".loop-sheet-result")
        assert page.inner_text("#funds-display") == "Funds: 300"
        page.click(".loop-sheet-buy")
        page.wait_for_function("document.getElementById('recycle-count').innerText === '10'")
        assert not page.is_visible("#loop-sheet")
        assert page.page_errors == []
        browser.close()


def test_advance_is_a_wide_bar_with_the_circular_share_round_it(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        bar = page.locator("#loop-dock-advance")
        page.wait_for_selector(".loop-bar-ring", state="attached")
        assert "0% circular" in bar.inner_text()
        assert bar.bounding_box()["width"] > 290
        page.tap("#repair-invest-button")
        page.wait_for_function("document.querySelector('.loop-bar-label').textContent.includes('6% circular')")
        assert page.evaluate("document.querySelector('.loop-bar-fill').style.strokeDasharray").startswith("6")
        bar.tap()
        page.wait_for_function("document.getElementById('cycle-display').innerText.includes('2')")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.page_errors == []
        browser.close()


def test_the_circular_percent_is_pinned_with_a_band_pattern_and_word(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_phone(p, base, width=320, height=640)
        page.wait_for_selector("#loop-pin:visible")
        assert "0%" in page.inner_text("#loop-pin") and "Straight line" in page.inner_text("#loop-pin")
        page.locator("#loop-ring-node-recycle").tap()
        page.locator("#loop-sheet-slider").fill("100")
        page.click(".loop-sheet-buy")
        page.wait_for_function("document.getElementById('loop-pin').dataset.band === 'closed'")
        page.evaluate("window.scrollTo(0, 2000)")
        assert page.locator("#loop-pin").bounding_box()["y"] == 44
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth") and page.page_errors == []
        browser.close()
