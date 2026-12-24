"""R4-SMPC-1: the Desktop boot's scan and treatment chips, dragged onto a bed or pressed then placed."""

import pytest

from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def _desktop(p, base):
    browser, page = open_game(p, base, 1280, 800)
    page.goto(base + "pc.html#play")
    page.wait_for_function("window.stationMedicView && window.stationMedicView() && document.querySelector('#job-chips .job-chip')", timeout=90000)
    return browser, page


def test_dragging_a_treatment_onto_the_bed_uses_it(base):
    with sync_playwright() as p:
        browser, page = _desktop(p, base)
        chip = page.locator("[data-testid='station-medic-job-treat-0']")
        assert chip.is_visible()
        chip.drag_to(page.locator("[data-testid='station-medic-patient-0']"))
        page.wait_for_selector("#result-card:not([hidden])")
        assert page.evaluate("window.stationMedicView().tally.treats") == 1
        assert page.locator(".job-mark").count() == 0 and not page.locator("#job-chips").is_visible()   # nothing left to drag
        assert page.page_errors == []
        browser.close()


def test_the_bedside_takes_a_drop_and_the_keyboard_can_do_the_same(base):
    with sync_playwright() as p:
        browser, page = _desktop(p, base)
        chip = page.locator("[data-testid='station-medic-job-treat-0']")
        chip.click()
        assert chip.get_attribute("aria-pressed") == "true"
        assert page.locator("#patients .job-mark").first.inner_text() == "Can use it"
        page.keyboard.press("Escape")
        assert chip.get_attribute("aria-pressed") == "false" and page.locator(".job-mark").count() == 0
        chip.drag_to(page.locator("#bedside-signs"))
        page.wait_for_selector("#result-card:not([hidden])")
        page.click("#restore-button")
        page.click("#confirm-dialog-overlay button:has-text('Restore it')")
        page.focus("[data-testid='station-medic-job-treat-0']")
        page.keyboard.press("Enter")
        page.focus("[data-testid='station-medic-patient-0']")
        page.keyboard.press("Enter")
        page.wait_for_selector("#result-card:not([hidden])")
        assert page.evaluate("window.stationMedicView().tally.treats") == 2
        assert page.page_errors == []
        browser.close()


def test_the_classic_page_has_no_chips(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        assert page.locator("#job-chips").count() == 0
        browser.close()
