"""The Desktop page (pc.html): nothing hides behind the pinned hotkey bar."""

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
def test_nothing_hides_behind_the_hotkey_bar(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page, errors = _desktop(p, base, width, height)
        try:
            page.wait_for_selector("#view-hotbar", state="attached")
            page.wait_for_selector("#cover-bet-button", state="attached")
            page.evaluate("document.querySelector('#cover-bet-button').scrollIntoView({block: 'nearest'})")
            assert page.evaluate(CLEAR, "#cover-bet-button")
            for _ in range(20):                                             # play the run to its end
                if page.locator("#new-run-button").is_visible():
                    break
                page.click("#resolve-event-button")
                page.wait_for_timeout(200)
            page.wait_for_selector("#noyvj-report-offer", timeout=20000)
            bar = page.locator("#view-hotbar").bounding_box()
            for selector in ["#noyvj-report-offer", ".noyvj-pw-card"]:
                for i in range(page.locator(selector).count()):
                    card = page.locator(selector).nth(i).bounding_box()
                    assert card["y"] + card["height"] <= bar["y"], selector
            assert errors == []
        finally:
            browser.close()
