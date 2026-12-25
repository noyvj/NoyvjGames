"""The Desktop extras and the phone layout in a real browser (skipped when Pyodide's CDN is unreachable)."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")
LOADED = "document.querySelector('#engine-status').textContent === ''"


def test_desktop_keys_menu_group_orders_and_zoom(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base)
        page.goto(base + "pc.html#play")
        page.wait_for_function(LOADED, timeout=90000)
        ev = page.evaluate
        page.keyboard.press("1")
        assert ev("LastLineApp.view.run.built") == 0, "a number picks a tower on the Desktop page"
        page.keyboard.press("e")
        page.keyboard.press("Enter")
        assert ev("LastLineApp.view.run.built") == 1
        page.hover('#board [data-testid="last-line-pad-D"]')
        assert "hits alone" in page.inner_text("#hover-card")
        page.click('#board [data-testid="last-line-pad-D"]', button="right")
        assert ev("LastLineApp.armed") is None and page.is_hidden("#pad-menu"), "the first right click puts the tower down"
        page.click('#board [data-testid="last-line-pad-D"]', button="right")
        page.click('[data-testid="last-line-menu-build-thorn"]')
        assert ev("LastLineApp.view.run.built") == 2
        page.click('[data-testid="last-line-order-keep-1"]')
        page.keyboard.press("a")
        assert ev("LastLineApp.groupSize()") == 2
        page.keyboard.press("Escape")
        page.keyboard.press("r")
        assert "steps" in page.inner_text("#routes-note")
        page.keyboard.down("f")
        assert page.is_visible("#preview-note") and page.locator("#board .c-bud").count() == 0
        page.keyboard.up("f")
        assert page.is_hidden("#preview-note")
        page.keyboard.press("+")
        assert ev("LastLineApp.zoom.level()") > 1 and page.is_visible("#minimap") and ev("document.querySelector('#minimap').childElementCount") > 3
        page.keyboard.press("0")
        assert ev("LastLineApp.zoom.level()") == 1
        page.click('[data-testid="last-line-new-run"]')
        page.click('[data-testid="confirm-dialog-confirm"]')
        page.keyboard.press("Shift+Digit1")
        assert ev("LastLineApp.view.run.built") == 2
        assert ev("document.documentElement.scrollHeight") <= 800 and page.page_errors == []
        browser.close()


def test_phone_sheet_chips_range_card_and_send_bar(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        ev = page.evaluate
        assert page.is_visible("#pad-sheet") and page.is_hidden("#sheet-body")
        x, y = ev("(()=>{const n=document.querySelector('#board [data-testid=\"last-line-pad-D\"]');n.scrollIntoView({block:'center'});"
                  "const r=n.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
        page.mouse.click(x + 11, y + 2)                                  # near the plinth is enough
        assert page.is_visible("#sheet-body") and "Plinth D" in page.inner_text("#sheet-title")
        page.click('[data-testid="last-line-sheet-range"]')
        assert ev("document.querySelectorAll('[data-marks=range] *').length") > 0 and ev("LastLineApp.view.run.built") == 0
        page.click('[data-testid="last-line-build-thorn"]')
        page.click('[data-testid="last-line-chip-H"]')
        page.click('[data-testid="last-line-quick-thorn"]')
        assert ev("LastLineApp.view.run.built") == 2
        send = page.locator("#send-button").bounding_box()
        assert send["width"] > 280 and send["height"] >= 56
        page.click('[data-testid="last-line-send"]')
        page.click('[data-testid="last-line-ff"]')
        assert "2x" in page.inner_text("#ff-chip")
        page.wait_for_selector("#wave-card:not([hidden])", timeout=60000)
        assert "hits landed" in page.inner_text("#wave-card")
        page.click('[data-testid="last-line-wave-card-close"]')
        assert page.is_hidden("#wave-card") and ev("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
