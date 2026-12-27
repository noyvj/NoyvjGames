"""Desktop: the lamp and the clockwork are clicked in the picture, so a short window must not crop them out of it."""

import pytest

from browser_helpers import open_game


@pytest.mark.parametrize("width,height", [(1280, 720), (1440, 900), (1920, 1080)])
def test_lamp_and_clockwork_are_in_the_picture(base, width, height):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.goto(base + "pc.html#play")
        page.wait_for_selector("#pc-hot-lamp[transform]", state="attached", timeout=90000)
        page.wait_for_timeout(1500)
        for spot in ("lamp", "clockwork"):
            assert page.evaluate("""id => { const s = document.getElementById('scene').getBoundingClientRect(),
                r = document.querySelector('#pc-hot-' + id + ' .pc-hot-ring').getBoundingClientRect(), y = r.top + r.height / 2;
                return r.height > 0 && y > s.top + 4 && y < s.bottom - 4 ; }""", spot), spot
        browser.close()
