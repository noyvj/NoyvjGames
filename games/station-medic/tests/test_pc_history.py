"""R4-SMPC-6: the Desktop history list on the real page."""

import pytest

from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def test_the_history_list_rewinds_reruns_and_respects_ironman(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1280, 800)
        page.goto(base + "pc.html#play")
        page.wait_for_function("window.stationMedicView && window.stationMedicView() && document.querySelector('#history-panel')", timeout=90000)
        assert "Nothing done yet" in page.inner_text("#history-panel")
        page.evaluate("window.stationMedicSend({ action: 'borrow', item: 0 })")
        page.evaluate("window.stationMedicSend({ action: 'borrow', item: 0 })")
        steps = page.locator(".history-step")
        assert steps.count() == 3 and steps.nth(2).get_attribute("aria-current") == "step"
        steps.nth(0).click()                                   # back to the start
        assert page.evaluate("window.stationMedicView().shift.cost") == 0
        assert "ready to run again" in steps.nth(2).inner_text().lower()
        assert page.evaluate("document.activeElement.dataset.step") == "0"
        page.focus(".history-step[data-step='2']")             # the keyboard way forward
        page.keyboard.press("Enter")
        assert page.evaluate("window.stationMedicView().shift.cost") == 2
        page.evaluate("window.stationMedicSend({ action: 'restore' })")
        assert steps.count() == 0
        page.evaluate("window.stationMedicSend({ action: 'ironman', on: true })")
        page.evaluate("window.stationMedicSend({ action: 'borrow', item: 0 })")
        assert "cannot be undone" in page.inner_text("#history-panel")
        assert steps.nth(0).get_attribute("aria-disabled") == "true"
        steps.nth(0).click(force=True)                       # Playwright treats aria-disabled as disabled
        assert page.evaluate("window.stationMedicView().shift.cost") == 1
        assert page.evaluate("document.documentElement.scrollWidth") <= 1280
        assert page.page_errors == []
        browser.close()
