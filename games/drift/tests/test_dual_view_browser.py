"""I-10 in the real page: two columns on a wide screen with a linked hover highlight, one column and tabs at phone width."""
import pytest
from browser_helpers import open_game

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def _open_both(page):
    for expected in ("2", "3"):
        page.click("#advance-round-button")
        page.wait_for_function(f"document.getElementById('round-display').innerText === 'Round {expected}'")
    page.click("#neighbor-open-button")
    page.click("#dual-toggle-button")
    page.wait_for_function("document.querySelector('#dual-body .dual-col--neighbor') !== null")


def test_wide_screen_shows_both_columns_and_hover_lights_the_same_measure_in_both(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 1440, 900)
        _open_both(page)
        assert page.is_visible(".dual-col--region") and page.is_visible(".dual-col--neighbor")
        assert page.is_hidden(".dual-tabs")
        page.hover(".dual-col--region .dual-row[data-metric='strain']")
        color = page.evaluate(
            "getComputedStyle(document.querySelector('.dual-col--neighbor .dual-row[data-metric=\"strain\"]')).borderLeftColor"
        )
        other = page.evaluate(
            "getComputedStyle(document.querySelector('.dual-col--neighbor .dual-row[data-metric=\"funds\"]')).borderLeftColor"
        )
        assert color == "rgb(201, 161, 60)" and other != color
        assert page.page_errors == []
        browser.close()


def test_phone_width_shows_one_column_at_a_time_through_tabs(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 360, 740)
        _open_both(page)
        assert page.is_visible(".dual-tabs")
        assert page.is_visible(".dual-col--region") and page.is_hidden(".dual-col--neighbor")
        page.click("button[data-act='dual:tab:neighbor']")
        page.wait_for_function("document.querySelector('.dual-grid').dataset.dualTab === 'neighbor'")
        assert page.is_visible(".dual-col--neighbor") and page.is_hidden(".dual-col--region")
        assert page.get_attribute("button[data-act='dual:tab:neighbor']", "aria-selected") == "true"
        assert page.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
        assert page.page_errors == []
        browser.close()
