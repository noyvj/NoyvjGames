"""The Desktop page (pc.html): the notebook search box and the pinned scene cover nothing."""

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
def test_the_search_box_and_the_pinned_scene_cover_nothing(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page, errors = _desktop(p, base, width, height)
        try:
            page.wait_for_selector("#pc-topbar > .game-toolbar > #pc-notebook-search", state="attached")
            page.wait_for_timeout(2500)
            for _ in range(3):                                              # the crew log opens on a first visit
                if page.locator("#pc-backdrop").is_visible():
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(500)
            for selector in ["#pc-notebook-search", "#noyvj-tools-button", "#pc-menu-button",
                             "#pc-topbar .pc-icon-button"]:
                assert page.evaluate(CLEAR, selector), selector
            page.click("#next-scene-button")
            page.click(".scene-list .pin-btn")
            pinned = page.locator(".lexis-pinned-scene").bounding_box()
            assert pinned["y"] + pinned["height"] <= page.locator(".ad-bar").bounding_box()["y"]
            assert pinned["y"] + pinned["height"] <= page.locator("#pc-hintbar").bounding_box()["y"]
            assert errors == []
        finally:
            browser.close()
