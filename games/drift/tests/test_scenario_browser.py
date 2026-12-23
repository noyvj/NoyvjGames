"""I-2 in the real page: build a scenario from the sliders, then load a code."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_the_builder_starts_and_shares_a_scenario(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelectorAll('.tutorial-overlay, #tutorial-overlay').forEach(e => e.remove())")
        page.click("#scenario-toggle-button", force=True)
        assert page.locator("#scenario-panel input[type=range]").count() == 6
        page.fill("#scenario-income", "5")
        page.click("#scenario-build-button", force=True)
        page.wait_for_function("document.querySelector('#scenario-result').textContent.includes('80 income')")
        code = page.input_value("#scenario-code-input")
        assert code.startswith("SC-")
        page.fill("#scenario-code-input", "nonsense")
        page.click("#scenario-load-button", force=True)
        page.wait_for_function("document.querySelector('#scenario-result').textContent.includes('not a scenario code')")
        assert page.page_errors == []
        browser.close()
