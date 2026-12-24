"""The Desktop extras really start on the real page (pc.js runs in the head, so each must wait for the page)."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_desktop(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
    return browser, page


def test_the_mail_reader_and_hud_sliders_are_built(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        assert page.locator("#letters-pane-wrapper #letters-reader").count() == 1
        assert page.locator("#settings-panel #hud-scale-slider").count() == 1
        page.evaluate("const s = document.getElementById('hud-scale-slider'); s.value = 1.2; s.dispatchEvent(new Event('input'))")
        page.wait_for_function("getComputedStyle(document.getElementById('pc-readouts')).transform.indexOf('1.2') !== -1")
        assert page.page_errors == []
        browser.close()
