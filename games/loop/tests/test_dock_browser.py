"""H-11: the three-tab bottom dock on a narrow screen (and no dock on a wide one)."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")

SHOWN = "(s) => { const n = document.querySelector(s); return !!n && n.offsetParent !== null; }"


def test_the_dock_shows_one_tab_at_a_time_on_a_phone(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=360, height=740)
        page.wait_for_selector("#loop-dock.mobile-docked")
        page.evaluate("document.getElementById('tutorial-overlay') && (document.getElementById('tutorial-overlay').hidden = true)")
        page.click("#loop-dock >> text=Invest")
        assert page.evaluate(SHOWN, "#circularity") and not page.evaluate(SHOWN, "#chain-flow-section")
        page.click("#loop-dock >> text=Stats")
        assert page.evaluate(SHOWN, "#status") and not page.evaluate(SHOWN, "#circularity")
        page.click("#loop-dock-advance")
        assert "Cycle 2" in page.inner_text("#cycle-display")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.page_errors == []
        browser.close()


def test_a_wide_screen_has_no_dock(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=1280, height=800)
        assert not page.evaluate(SHOWN, "#loop-dock")
        assert page.evaluate(SHOWN, "#circularity") and page.evaluate(SHOWN, "#chain-flow-section")
        browser.close()


TOAST_BOX = """() => { const t = document.getElementById('achievement-toast'); t.hidden = false;
  const r = t.getBoundingClientRect(); return [r.top, r.bottom, innerHeight]; }"""


@pytest.mark.parametrize("width,height", [(360, 740), (1280, 800)])
def test_the_toast_stays_a_small_box_inside_the_window_after_scrolling(base, width, height):
    """QA-2: #game's backdrop-filter used to pin the toast to the panel: off screen once scrolled, and on a phone
    stretched over the whole page."""
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=width, height=height)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        top, bottom, window_height = page.evaluate(TOAST_BOX)
        assert 0 <= top < bottom <= window_height and bottom - top < 120, (top, bottom, window_height)
        browser.close()
