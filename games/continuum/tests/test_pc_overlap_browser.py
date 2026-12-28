"""The Desktop page (pc.html): no building button sits under the readout chips."""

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


UNDER = """() => { const readouts = [...document.querySelectorAll("#pc-hud > *")].map(n => n.getBoundingClientRect())
    .filter(r => r.width);
  return [...document.querySelectorAll("#hamlet-chips .hamlet-chip")].filter(chip => { const c = chip.getBoundingClientRect();
    return readouts.some(r => c.left < r.right && c.right > r.left && c.top < r.bottom && c.bottom > r.top); })
    .map(chip => chip.id); }"""


@pytest.mark.parametrize("width,height", [(1280, 720), (1440, 900), (1920, 1080)])
def test_no_building_button_sits_under_the_readout_chips(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page, errors = _desktop(p, base, width, height)
        try:
            page.wait_for_selector("#pc-hud > *", state="attached")
            page.wait_for_selector("#hamlet-chips .hamlet-chip", state="attached")
            page.wait_for_timeout(1500)                                     # the camera settles and the chips are placed
            assert page.evaluate(UNDER) == []
            assert errors == []
        finally:
            browser.close()
