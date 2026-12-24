"""A whole sector by clicks, a medal, an unlock, and a save and load through the engine."""

import json

from browser_helpers import open_game
from helpers import PLANS
from playwright.sync_api import sync_playwright


def arrange(page, ring):
    """Put `ring` on the board with slot and shelf clicks."""
    def have():
        return page.eval_on_selector_all("#ring .slot", "els => els.map(e => e.dataset.module)")
    for slot, module in enumerate(ring):
        now = have()
        if now[slot] == module:
            continue
        later = [i for i in range(slot + 1, len(now)) if now[i] == module]
        if later:
            page.click('#ring [data-slot="%d"]' % slot)
            page.click('#ring [data-slot="%d"]' % later[0])
        else:
            if now.count(module) >= 2:
                spare = max(i for i, m in enumerate(now) if m == module)
                clear_selection(page)
                page.click('#ring [data-slot="%d"]' % spare)
                page.click('#shelf [data-module="%s"]' % ("shield" if now.count("shield") < 2 else "coolant"))
            clear_selection(page)
            page.click('#ring [data-slot="%d"]' % slot)
            page.click('#shelf [data-module="%s"]' % module)
        clear_selection(page)
        assert have()[slot] == module


def clear_selection(page):
    pressed = page.query_selector('#ring .slot[aria-pressed="true"]')
    if pressed:
        pressed.click()


def play_sector(page, sector, kind="quick"):
    page.click('[data-sector="%s"]' % sector)
    for fight in PLANS[sector][kind]:
        arrange(page, fight["ring"])
        page.click("#engage-button")
        for swaps, overclock in fight["moves"]:
            for i in swaps:
                clear_selection(page)
                page.click('#ring [data-slot="%d"]' % i)
                page.click('#ring [data-slot="%d"]' % ((i + 1) % len(fight["ring"])))
            if overclock:
                page.click("#overclock-button")
            page.click("#fire-button")
    page.wait_for_selector("#result-panel", state="visible")


def test_clear_a_sector_unlock_a_module_save_and_load(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        try:
            play_sector(page, "s01")
            assert page.is_visible("#result-score")
            assert page.inner_text("#result-medals").count("★") >= 2
            page.click("#chart-button")
            assert page.inner_text("#stat-cleared") == "1/12"
            cores = int(page.inner_text("#stat-cores"))
            assert cores >= 2
            page.click("#tree-toggle-button")
            page.click('.noyvj-st-btn[data-node="missile"]')
            assert page.inner_text("#stat-cores") == str(cores - 2)
            assert page.get_attribute('#shelf [data-module="missile"]', "aria-disabled") == "false"
            saved = page.evaluate("JSON.stringify(window.pyodide.globals.get('get_state')().toJs({dict_converter: Object.fromEntries}))")
            assert "missile" in json.loads(saved)["progress"]["nodes"]
            page.reload()                                           # the browser's own copy comes back
            page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
            assert page.inner_text("#stat-cleared") == "1/12"
            assert page.get_attribute('#shelf [data-module="missile"]', "aria-disabled") == "false"
            page.evaluate("localStorage.clear()")
            page.reload()
            page.wait_for_function("document.querySelector('#engine-status').textContent === ''", timeout=90000)
            assert page.inner_text("#stat-cleared") == "0/12"
            page.evaluate("(s) => window.pyodide.globals.get('load_state')(window.pyodide.toPy(JSON.parse(s)))", saved)
            assert page.inner_text("#stat-cleared") == "1/12"
            assert page.page_errors == []
        finally:
            browser.close()
