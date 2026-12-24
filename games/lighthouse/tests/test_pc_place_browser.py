"""R4-LHPC-1: the lamp, clockwork and trouble spots on the picture work by mouse and keyboard."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_desktop(p, base, width=1280, height=800):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function("document.getElementById('engine-status').textContent === ''", timeout=90000)
    page.wait_for_selector("#pc-hot-lamp")
    if page.is_visible("#content-note-ok"):
        page.click("#content-note-ok")
    return browser, page


def test_the_spots_plan_in_the_evening_and_act_at_night(base):
    with sync_playwright() as p:
        browser, page = open_desktop(p, base)
        assert "plan tonight" in page.get_attribute("#pc-hot-lamp", "aria-label")
        assert page.get_attribute("#pc-hot-trouble", "display") == "none"
        page.focus("#pc-hot-clockwork")
        page.keyboard.press("Enter")
        assert page.evaluate("document.activeElement.id") == "task-wind"
        page.click("#light-lamp-button")
        page.wait_for_function("window.lighthouseApi.view().phase === 'night'")
        page.focus("#pc-hot-lamp")
        page.keyboard.press(" ")
        page.wait_for_selector("#pc-lamp-menu", state="visible")
        page.keyboard.press("Escape")
        page.wait_for_selector("#pc-lamp-menu", state="hidden")
        assert not page.is_visible("#pc-menu-panel")
        page.click("#pc-hot-lamp .pc-hot-ring")
        page.click("#pc-lamp-menu button:has-text('Storm')")
        page.wait_for_function("window.lighthouseApi.view().beam.level === 'storm'")
        assert page.is_hidden("#pc-lamp-menu") and page.page_errors == []
        browser.close()
