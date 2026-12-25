"""R4-THPC browser tests: the Desktop windows, the region menu, typed funding and the window layouts."""
import pytest
from browser_helpers import open_game  # noqa: F401  the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

GONE = "document.querySelectorAll('#opening-screen, #tutorial-card').forEach(n => n.remove())"


def _desktop(p, base, rounds=0):
    browser = p.chromium.launch()
    context = browser.new_context(viewport={"width": 1280, "height": 800}, service_workers="block")
    context.route("**/*fastapicloud*/**", lambda route: route.abort())
    page = context.new_page()
    page.page_errors = []
    page.on("pageerror", lambda error: page.page_errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function("!!(window.pyodide && window.pyodide.globals.get('desk_data'))", timeout=90000)
    page.wait_for_function("document.querySelector('#output-invest-button').textContent !== 'Loading...'")
    page.evaluate(GONE)
    for _ in range(rounds):
        page.evaluate("document.getElementById('advance-round-button').click()")
    return browser, page


def test_windows_share_a_cursor_open_a_round_and_keep_a_ledger(base):
    with sync_playwright() as p:
        browser, page = _desktop(p, base, rounds=4)
        page.evaluate("document.getElementById('desk-panes-panel-button').click()")
        page.locator(".desk-pane-svg").first.focus()
        page.keyboard.press("Home")
        readouts = page.locator(".desk-pane-readout").all_inner_texts()[:3]
        assert all(text.startswith("Round 1:") for text in readouts)
        page.keyboard.press("Enter")
        assert page.inner_text("#desk-round-panel caption") == "Round 1"
        page.evaluate("document.getElementById('desk-chart-panel-button').click()")
        page.locator('button[data-line="b"]').click()
        assert page.locator(".desk-chart-svg polyline").count() == 2
        page.locator('button[data-line="b"]').click()
        for name in ("desk-data-panel", "desk-log-panel", "desk-bank-panel"):
            page.evaluate(f"document.getElementById('{name}-button').click()")
            assert page.locator(f"#{name}").is_visible()
        assert "Total in the bank" in page.inner_text("#desk-bank-panel")
        assert page.page_errors == []
        browser.close()


def test_region_menu_typed_funding_and_layouts(base):
    with sync_playwright() as p:
        browser, page = _desktop(p, base)
        page.locator("#b-region-card .desk-region-menu-button").click()
        page.locator('#desk-region-menu button[data-act="pin"]').click()
        assert page.evaluate("document.getElementById('b-region-card').parentElement.id") == "pc-side"
        page.locator("#b-region-card .desk-region-menu-button").click()
        page.locator('#desk-region-menu button[data-act="pin"]').click()
        page.locator("#b-preserve-count").click()
        page.keyboard.press("ArrowUp")
        page.keyboard.press("Shift+ArrowUp")
        assert page.input_value("#desk-fund input") == "150"
        page.keyboard.press("Enter")
        assert page.inner_text("#b-preserve-count") == "0"  # nothing is spent before the confirmation
        page.locator("#confirm-dialog-confirm").click()
        assert page.inner_text("#b-preserve-count") == "6"
        page.keyboard.press("F2")
        page.wait_for_function("!document.getElementById('desk-data-panel').hidden && !document.getElementById('desk-log-panel').hidden")
        assert page.page_errors == []
        browser.close()
