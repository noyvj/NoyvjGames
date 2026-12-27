"""The achievement toast and the floating sparks. #game's backdrop filter used to pin its fixed overlays to the game panel instead of the window."""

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


@pytest.mark.parametrize("width,height", [(360, 740), (1440, 900)])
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


def test_a_spark_appears_where_it_was_put_after_scrolling(base):
    with sync_api.sync_playwright() as p:
        browser, page = open_game(p, base, width=1280, height=800)
        page.evaluate("window.scrollTo(0, 600)")
        left, top = page.evaluate("""() => { const f = document.createElement('span'); f.className = 'floater';
          f.textContent = '*'; f.style.left = '100px'; f.style.top = '200px'; f.style.animation = 'none';
          document.getElementById('spark-layer').appendChild(f);
          const r = f.getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; }""")
        assert abs(left - 100) < 2 and abs(top - 200) < 2, (left, top)
        browser.close()
