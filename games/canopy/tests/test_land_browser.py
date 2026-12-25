"""The river maps (and the other R4 additions) in a real browser at phone and desktop widths."""

import pytest

from browser_helpers import open_game

sync_playwright = pytest.importorskip("playwright.sync_api").sync_playwright

NO_OVERFLOW = "document.documentElement.scrollWidth <= window.innerWidth"


@pytest.mark.parametrize("width,height", [(320, 640), (1280, 800)])
def test_a_river_map_starts_from_activities(base, width, height):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.wait_for_function("document.querySelector('#clear-button').textContent !== 'Loading...'")
        page.wait_for_function("!!window.CanopyGrove")
        page.evaluate("document.querySelector('#grove-toggle-button').click()")
        page.evaluate("window.CanopyGrove.open('land')")
        page.click("#land-start-split_creek")
        page.click("#land-start-split_creek")  # the second press confirms
        page.wait_for_selector("#plot-2.plot-river")
        assert page.is_visible("#level-box") and "Split Creek" in page.inner_text("#level-status")
        assert page.evaluate(NO_OVERFLOW)
        page.evaluate("document.querySelector('#level-leave-button').click()")
        page.wait_for_function("!document.querySelector('#plot-2').classList.contains('plot-river')")
        assert page.page_errors == []
        browser.close()


@pytest.mark.parametrize("width,height", [(320, 640), (1280, 800)])
def test_a_farmers_board_works_with_the_keyboard_and_fits(base, width, height):
    with sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.wait_for_function("!!window.CanopyGrove && document.querySelector('#clear-button').textContent !== 'Loading...'")
        page.evaluate("document.querySelector('#grove-toggle-button').click()")
        page.evaluate("window.CanopyGrove.open('farmers')")
        page.evaluate("document.querySelector('#farm-open-maren').click()")
        page.focus("#farm-square-0")
        page.keyboard.press("Enter")
        assert "tree planted" in page.get_attribute("#farm-square-0", "aria-label")
        page.wait_for_function("document.activeElement.id === 'farm-square-0'")
        page.keyboard.press("ArrowRight")
        assert page.evaluate("document.activeElement.id") == "farm-square-1"
        assert page.evaluate(NO_OVERFLOW)
        assert page.evaluate("document.querySelector('.farm-board').getBoundingClientRect().right <= window.innerWidth")
        assert page.page_errors == []
        browser.close()
