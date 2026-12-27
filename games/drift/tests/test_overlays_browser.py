"""The achievement toast (a narrow phone drops the filter, so only wider screens had this). #game's backdrop filter used to pin its fixed overlays to the game panel instead of the window."""

import pytest

from browser_helpers import open_game

sync_api = pytest.importorskip("playwright.sync_api")

# Show one overlay with some words in it, then give its box and whether anything is drawn on top of its middle.
SHOW = """(id) => { const t = document.getElementById(id);
  t.hidden = false; t.classList.add('visible');
  (t.querySelector('p') || t).textContent = 'Achievement unlocked: a fairly long achievement name';
  t.style.transition = t.style.animation = 'none'; t.style.pointerEvents = 'auto';
  const r = t.getBoundingClientRect();
  const clear = t.contains(document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2));
  t.style.pointerEvents = ''; t.hidden = true;
  return [r.top, r.bottom, innerHeight, clear]; }"""


@pytest.mark.parametrize("width,height", [(900, 700), (1440, 900)])
def test_the_toast_stays_inside_the_window_after_scrolling(base, width, height):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=width, height=height)
        page.wait_for_timeout(1000)  # the phone strips and layout styles are added after the engine is ready
        for scroll in (0, 0.5, 1):
            page.evaluate("s => window.scrollTo(0, s * (document.body.scrollHeight - innerHeight))", scroll)
            for overlay in ["achievement-toast"]:
                top, bottom, window_height, clear = page.evaluate(SHOW, overlay)
                assert 0 <= top < bottom <= window_height and bottom - top < 120, (overlay, scroll, top, bottom)
                assert clear, (overlay, scroll, "covered by something else")
        browser.close()
