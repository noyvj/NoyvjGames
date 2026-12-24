"""R4-THMO-6: two regions overlaid on one chart with the gap shaded, by pinch or by tapping two thumbnails."""

import pytest

from test_phone_tabs import _phone


def _rounds(game_env, n=4):
    for _ in range(n):
        game_env.advance_round()
    return game_env.module


def test_the_overlay_draws_both_lines_the_gap_and_a_sentence(game_env):
    m = _rounds(game_env)
    m.region_b.temperature_history[-1] += 2.0
    html = m.region_overlay_html("a", "b")
    assert "overlay-gap" in html and "overlay-line--first" in html and "overlay-line--second" in html
    assert "Region B is 2.0\u00b0 warmer than Region A" in html
    assert "Region A (solid)" in html and "Region B (dashed)" in html


def test_bad_pairs_say_why_instead_of_drawing(game_env):
    m = game_env.module
    assert "two rounds" in m.region_overlay_html("a", "b")
    _rounds(game_env)
    assert "different" in m.region_overlay_html("a", "a")
    assert "different" in m.region_overlay_html("a", "z")
    assert "not revealed" in m.region_overlay_html("a", "d")
    m.runstate.worst_case_region_revealed = True
    assert "overlay-svg" in m.region_overlay_html("a", "d")


PINCH = """([first, second]) => {
  const a = document.querySelector(first), b = document.querySelector(second);
  const make = (id, el, x, y) => new Touch({identifier: id, target: el, clientX: x, clientY: y});
  const fire = (type, el, list) => el.dispatchEvent(new TouchEvent(type, {bubbles: true, cancelable: true, touches: list, changedTouches: list}));
  fire('touchstart', a, [make(1, a, 40, 100), make(2, b, 280, 300)]);
  fire('touchmove', a, [make(1, a, 120, 170), make(2, b, 200, 230)]);
  fire('touchend', a, []);
}"""


def test_pinch_and_tap_open_the_overlay_on_a_phone(base):
    pytest.importorskip("playwright.sync_api")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = _phone(p, base)
        page.evaluate("() => { for (let i = 0; i < 4; i++) document.getElementById('advance-round-button').click(); }")
        page.evaluate(PINCH, ["#graph", "#b-graph"])
        assert page.is_visible("#compare-sheet")
        assert page.locator("#compare-result .overlay-gap").count() == 1
        assert "Region B" in page.inner_text("#compare-result")
        page.keyboard.press("Escape")
        assert page.is_hidden("#compare-sheet")

        page.click("#compare-regions-button")
        assert page.locator(".compare-pick").count() == 3   # Region D is not revealed
        page.click(".compare-pick[data-compare-key='a']")
        page.locator(".compare-pick[data-compare-key='c']").press("Enter")
        assert "Region C" in page.inner_text("#compare-result")
        box = page.locator(".compare-pick").first.bounding_box()
        assert box["height"] >= 44 and box["x"] + box["width"] <= 320
        assert page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 1
        page.click("#compare-close")
        assert page.is_hidden("#compare-sheet")
        assert not page.page_errors, page.page_errors
        browser.close()
