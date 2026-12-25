"""LA-13 / R4-HRMO-3: pinch zoom on the board; a second finger cancels the first finger's touch."""
import pytest
from browser_helpers import open_game  # the `base` fixture comes from conftest.py

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402

CELL = ("(xy) => { const s = document.querySelector('#board-holder svg'), "
        "T = parseFloat(document.getElementById('hr-cursor').getAttribute('width')), m = s.getScreenCTM(); "
        "return [m.a * (xy[0] + 0.5) * T + m.e, m.d * (xy[1] + 0.5) * T + m.f]; }")
POINTER = ("(a) => document.getElementById('board-holder').dispatchEvent(new PointerEvent(a.type, "
           "{pointerId: 1, pointerType: 'touch', button: 0, clientX: a.x, clientY: a.y, bubbles: true}))")
TWO_FINGERS = ("(a) => { const s = document.querySelector('#board-holder svg'); "
               "const t = (id, x) => new Touch({identifier: id, target: s, clientX: x, clientY: a.y}); "
               "s.dispatchEvent(new TouchEvent('touchstart', {touches: [t(1, a.x), t(2, a.x + 80)], "
               "changedTouches: [t(2, a.x + 80)], bubbles: true, cancelable: true})); }")


def test_a_second_finger_cancels_the_first_fingers_line(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 390, 844)
        page.wait_for_selector("#board-holder svg", state="attached")
        a = page.evaluate(CELL, [3, 0])
        b = page.evaluate(CELL, [2, 0])
        page.evaluate(POINTER, {"type": "pointerdown", "x": a[0], "y": a[1]})
        page.evaluate(POINTER, {"type": "pointermove", "x": b[0], "y": b[1]})
        assert page.text_content("#stat-laid") == "1"
        page.evaluate(TWO_FINGERS, {"x": a[0], "y": a[1]})
        assert page.text_content("#stat-laid") == "0"
        assert page.locator("#hr-lines [data-line]").count() == 0
        assert page.page_errors == []
        browser.close()


def test_zoom_buttons_and_keys_change_only_the_view(base):
    with sync_playwright() as p:
        browser, page = open_game(p, base, 320, 700)
        box = "document.querySelector('#board-holder svg').getAttribute('viewBox')"
        full = page.evaluate(box)
        assert page.is_hidden("#board-fit-button")
        page.click("#board-zoom-in-button")
        assert page.evaluate(box) != full and page.is_visible("#board-fit-button")
        page.click("#board-fit-button")
        assert page.evaluate(box) == full
        page.focus("#board-holder")
        page.keyboard.press("+")
        assert page.evaluate(box) != full
        page.keyboard.press("0")
        assert page.evaluate(box) == full
        assert page.text_content("#stat-laid") == "0" and page.evaluate("document.documentElement.scrollWidth") <= 320
        browser.close()
        browser, page = open_game(p, base)
        assert page.is_hidden("#board-zoom-in-button")
        browser.close()
