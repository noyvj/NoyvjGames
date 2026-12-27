"""Desktop at 1280x720: the strips above the world (goals, difficulty and so on) must not push the world and its
Mine button out of a page that cannot scroll."""

import pytest

from browser_helpers import open_game


@pytest.mark.parametrize("width,height", [(1280, 720), (1440, 900)])
def test_the_world_is_reachable_on_a_short_desktop_window(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.goto(base + "pc.html#play")
        page.wait_for_selector("#pc-stage #click-button", state="attached")
        page.wait_for_function("!!window.pyodide && !!window.pyodide.globals.get('get_state')", timeout=90000)
        box = page.locator("#earth-view").bounding_box()
        assert box["height"] > 250
        page.locator("#click-button").scroll_into_view_if_needed()
        # elementFromPoint, not Playwright's click: an overflow:hidden box can be scrolled by script, never by a player.
        page.hover("#pc-stagebar")
        page.evaluate("for (const n of document.querySelectorAll('#game, #pc-body, #game *')) "
                      "if (getComputedStyle(n).overflowY === 'hidden') n.scrollTop = 0")
        page.mouse.wheel(0, 2000)
        page.wait_for_timeout(300)
        assert page.evaluate("""() => { const b = document.getElementById('click-button'), r = b.getBoundingClientRect();
            return document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b; }""")
