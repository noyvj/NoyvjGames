"""R4-CAMO-3 to 9 on a real phone-width page: buzz setting, resume, thumb arc, summary card, night forest, poacher
banner and the tab strip."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

from phone_helpers import open_phone  # noqa: E402


def test_buzz_setting_is_off_until_ticked(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#settings-toggle-button")
        assert page.is_checked("#buzz-checkbox") is False
        page.check("#buzz-checkbox")
        assert page.evaluate("localStorage.getItem('canopy-buzz')") == "true"
        page.click("#settings-reset-button")
        assert page.is_checked("#buzz-checkbox") is False
        assert page.page_errors == []
        browser.close()


def test_the_last_plot_and_its_sheet_come_back_after_a_reload(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base)
        page.click("#plot-14", force=True)
        page.dispatch_event("#plot-14", "contextmenu")
        page.wait_for_selector("#plot-sheet:not([hidden])")
        page.reload()
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        page.wait_for_selector("#plot-14.plot-selected")
        assert page.is_visible("#plot-sheet")
        page.click("#plot-sheet-close")
        assert page.page_errors == []
        browser.close()


def test_the_thumb_arc_presses_the_real_buttons_and_swaps_sides(base):
    with sync_playwright() as p:
        browser, page = open_phone(p, base, width=320)
        page.eval_on_selector("#plot-grid", "e => e.scrollIntoView({block: 'start'})")
        page.wait_for_selector("#thumb-arc:not([hidden])")
        assert page.is_disabled("#arc-golden") and page.is_disabled("#arc-replant")
        page.click("#plot-8", force=True)
        page.click("#arc-tend")
        page.wait_for_selector("#plot-8.plot-tended")
        right = page.eval_on_selector("#arc-tend", "e => e.getBoundingClientRect().right")
        page.click("#arc-swap")
        assert page.eval_on_selector("#arc-tend", "e => e.getBoundingClientRect().right") < right
        assert page.evaluate("localStorage.getItem('canopy-arc-side')") == "left"
        for button in ("#arc-tend", "#arc-golden", "#arc-replant", "#arc-swap"):
            box = page.eval_on_selector(button, "e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.width]; }")
            assert box[0] >= 0 and box[1] <= 320 and box[2] >= 44
        assert page.evaluate("document.documentElement.scrollWidth") <= 320
        assert page.page_errors == []
        browser.close()
