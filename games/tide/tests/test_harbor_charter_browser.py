"""GD-2 and GD-10 in the real page: the Charter skill tree draws and buys, a pier style changes the scene, the trial map
opens, Play replaces the run with a trial, and at phone width nothing scrolls sideways. Nothing may throw."""
import json

import pytest
from browser_helpers import READY, open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CHARTER = {"owned": [], "runs": 5, "ach": 18, "pier": "driftwood"}


def ready(page):
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_function("document.querySelector('#output-invest-button').textContent !== 'Loading...'")


def test_the_charter_tree_the_pier_and_the_trial_map_in_a_real_browser(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("(r) => localStorage.setItem('tide-charter-v1', r)", json.dumps(CHARTER))
        page.reload()
        ready(page)
        page.evaluate("document.querySelector('#tide-boards').closest('details,section,div') && "
                      "document.querySelectorAll('#tide-boards details').forEach(d => d.open = true)")
        page.wait_for_selector("#charter-tree .noyvj-st-btn", state="attached", timeout=20000)
        assert "11 earned" in page.text_content("#charter-board-body")
        buttons = page.locator("#charter-tree .noyvj-st-btn")
        assert buttons.count() == 5
        page.evaluate("document.querySelector('#charter-tree .noyvj-st-btn[data-node=pier_stone], "
                      "#charter-tree .noyvj-st-btn').scrollIntoView()")
        page.locator("#charter-tree .noyvj-st-btn", has_text="Stone pier").first.click()
        page.wait_for_function("JSON.parse(localStorage.getItem('tide-charter-v1')).owned.includes('pier_stone')")
        page.wait_for_selector("#charter-pier-stone", state="attached")
        page.click("#charter-pier-stone")
        page.wait_for_function("document.querySelector('#tide-scene').dataset.pier === 'stone'")
        assert page.evaluate("document.querySelector('#tide-pier') !== null")
        # the trial map: Play replaces the untouched run at once
        page.click("#trials-open-button")
        page.wait_for_selector("[role=dialog] .level-play", state="visible", timeout=20000)
        assert page.locator("[role=dialog] .level-card").count() == 10
        page.locator("[role=dialog] .level-play").first.click()
        page.wait_for_function("document.querySelector('#trial-status').textContent.startsWith('First Tide')", timeout=20000)
        assert "12 seasons left" in page.text_content("#trial-status")
        page.click("#advance-season-button")
        page.wait_for_function("document.querySelector('#trial-status').textContent.includes('11 seasons left')")
        assert page.page_errors == []
        browser.close()


def test_the_boards_do_not_scroll_sideways_on_a_phone(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        page.evaluate("(r) => localStorage.setItem('tide-charter-v1', r)", json.dumps(CHARTER))
        page.reload()
        ready(page)
        page.evaluate("document.querySelectorAll('#tide-boards details').forEach(d => d.open = true)")
        page.wait_for_selector("#charter-tree .noyvj-st-btn", state="attached", timeout=20000)
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
        sizes = page.evaluate("[...document.querySelectorAll('#tide-boards button')].filter(b => b.offsetParent)"
                              ".map(b => b.getBoundingClientRect().height)")
        assert sizes and min(sizes) >= 43
        assert page.page_errors == []
        browser.close()
