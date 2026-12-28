"""The Desktop page (pc.html): the pinned ledger ribbon stays off the chart's buttons."""

import pytest
from browser_helpers import READY, open_game


def _desktop(p, base, width, height):
    browser, page = open_game(p, base, width, height)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#pc-topbar > .game-toolbar", state="attached")
    return browser, page, errors


# True when the middle and the four inner corners of the element are all what a click there would reach.
CLEAR = """(s) => { const e = document.querySelector(s), r = e.getBoundingClientRect();
  return r.width > 0 && [[.5,.5],[.1,.2],[.9,.2],[.1,.8],[.9,.8]].every(([x, y]) => {
    const t = document.elementFromPoint(r.left + r.width * x, r.top + r.height * y);
    return t === e || e.contains(t); }); }"""


@pytest.mark.parametrize("width,height", [(1280, 720), (1440, 900), (1920, 1080)])
def test_the_ledger_ribbon_stays_off_the_chart_buttons(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page, errors = _desktop(p, base, width, height)
        try:
            page.wait_for_selector("#te-full-button", state="attached")
            page.wait_for_selector("#pc-stage > .te-ribbon", state="attached")
            page.wait_for_timeout(500)
            for selector in ["#te-full-button", "#te-select-button", "#te-overlay-button"]:
                assert page.evaluate(CLEAR, selector), selector
            page.evaluate("document.querySelector('#ghost-note').scrollIntoView({block: 'nearest'})")
            assert page.evaluate(CLEAR, "#ghost-note")
            assert errors == []
        finally:
            browser.close()
