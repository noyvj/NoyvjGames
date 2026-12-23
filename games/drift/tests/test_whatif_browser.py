"""GI-10 in the real page: play three rounds, open the What-if panel and replay one change."""

from browser_helpers import open_game
from playwright.sync_api import sync_playwright


def test_a_what_if_can_be_replayed(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.evaluate("document.querySelectorAll('.tutorial-overlay, #tutorial-overlay').forEach(e => e.remove())")
        for round_number in (2, 3, 4):
            page.click("#services-invest-button", force=True)
            page.click("#advance-round-button", force=True)
            page.wait_for_function(f"document.querySelector('#round-display').textContent.includes('{round_number}')")
        page.click("#scrubber-toggle-button", force=True)
        assert page.is_visible("#scrubber-panel")
        assert page.locator("#scrubber-round-select option").count() == 3
        # centred first: the fixed ad bar covers the bottom strip of the viewport
        page.eval_on_selector("#scrubber-run-button", "e => e.scrollIntoView({block: 'center'})")
        page.click("#scrubber-run-button", force=True)
        page.wait_for_function("document.querySelector('#scrubber-result').textContent.startsWith('What-if:')")
        assert page.locator("#trend-graph .trend-line--whatif").count() == 1
        assert page.page_errors == []
        browser.close()
