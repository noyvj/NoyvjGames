"""The phone controls in a real browser at 320px: zoom (R4-LGMO-3)."""

import contextlib

from browser_helpers import open_game

# A synthetic two-finger gesture on the board box: fingers start `a` apart and end `b` apart.
PINCH = """([a, b]) => {
  const sc = document.getElementById('board-scroll'), r = sc.getBoundingClientRect(), y = r.top + 30, x = r.left + r.width / 2;
  const t = (id, px) => new Touch({ identifier: id, target: sc, clientX: px, clientY: y });
  const fire = (type, list) => sc.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, touches: list, changedTouches: list }));
  fire('touchstart', [t(1, x - a / 2), t(2, x + a / 2)]);
  fire('touchmove', [t(1, x - b / 2), t(2, x + b / 2)]);
  fire('touchend', []);
}"""


@contextlib.contextmanager
def phone(base, width=320, height=640):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser, page = open_game(p, base, width, height)
        page.wait_for_selector("#lg-board")
        yield page
        assert not page.page_errors, page.page_errors
        browser.close()


def no_sideways_scroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


def level(page):
    return page.inner_text("#zoom-level")


def test_zoom_buttons_keys_pinch_and_double_tap(base):
    with phone(base) as page:
        assert level(page) == "100%"
        page.click("#zoom-in-button")
        assert level(page) == "125%"
        page.click("#switch-A")                      # a redraw keeps the zoom
        assert level(page) == "125%"
        page.evaluate("document.activeElement.blur()")
        page.keyboard.press("-")
        assert level(page) == "100%"
        page.evaluate(PINCH, [60, 120])
        assert level(page) == "200%"
        assert page.evaluate("document.getElementById('board-scroll').scrollWidth > document.getElementById('board-scroll').clientWidth")
        assert no_sideways_scroll(page)
        for _ in range(2):
            page.click("#board-scroll", position={"x": 140, "y": 8})
        assert page.get_attribute("#lg-fit-btn", "aria-pressed") == "true"
        assert page.evaluate("document.getElementById('board-scroll').scrollWidth <= document.getElementById('board-scroll').clientWidth + 1")


def chip_xy(page, chip=1):
    r = page.locator("#lg-board [data-chip='%d'] rect" % chip)
    return [float(r.get_attribute("x")), float(r.get_attribute("y"))]


def test_move_chips_by_tap_and_arrows_and_put_back(base):
    with phone(base) as page:
        page.evaluate("""() => { const p = window.LogicGatesPage;
          p.send({action: 'pick', pin: 's:in:A'}); p.send({action: 'pick', pin: 'd:out:Y'}); p.send({action: 'next'}); }""")
        page.locator("#palette button").first.click()
        start = chip_xy(page)
        page.click("#lg-move-btn")
        page.click("#lg-move-right")
        moved = chip_xy(page)
        assert moved != start and moved[0] % 20 == 0 and moved[1] % 20 == 0
        page.click("#lg-snap-toggle")
        page.click("#lg-move-down")
        assert chip_xy(page) == [moved[0], moved[1] + 4]
        page.click("#lg-board", position={"x": 60, "y": 130})
        assert chip_xy(page) != [moved[0], moved[1] + 4]
        assert page.evaluate("window.LogicGatesPage.view().board.wires") == 0      # tapping in move mode never wires
        assert no_sideways_scroll(page)
        page.reload()                                                             # the drawing choice stays on this device
        page.wait_for_selector("#lg-board [data-chip='1']")
        page.wait_for_function("document.querySelector(\"#lg-board [data-chip='1'] rect\").getAttribute('x') !== '%d'" % start[0])
        page.click("#lg-move-btn")
        page.click("#lg-move-reset")
        assert chip_xy(page) == start


FAKE_VIBRATE = "window.__buzz = []; Object.defineProperty(navigator, 'vibrate', { value: p => { window.__buzz.push(p); return true; } });"


def test_a_flip_ticks_a_solve_buzzes_and_the_box_turns_it_off(base):
    with phone(base) as page:
        page.evaluate(FAKE_VIBRATE)
        page.click("#switch-A")
        page.evaluate("""() => { const p = window.LogicGatesPage;
          p.send({action: 'pick', pin: 's:in:A'}); p.send({action: 'pick', pin: 'd:out:Y'}); }""")
        assert page.evaluate("window.__buzz") == [12, [90, 50, 140]]
        page.evaluate("document.getElementById('haptics-checkbox').click()")
        page.click("#switch-A")
        assert page.evaluate("window.__buzz.length") == 2


def test_reopening_shows_the_level_as_it_was_left(base):
    with phone(base) as page:
        page.evaluate("() => { const p = window.LogicGatesPage; p.send({action: 'pick', pin: 's:in:A'}); p.send({action: 'pick', pin: 'd:out:Y'}); }")
        page.click("#switch-A")
        page.click("#zoom-in-button")
        before = page.evaluate("window.LogicGatesPage.view()")
        flips = before["stats"]["flips"]
        page.reload()
        page.wait_for_function("window.LogicGatesPage.view() && window.LogicGatesPage.view().probe.inputs.A === 1")
        page.wait_for_function("document.getElementById('zoom-level').textContent === '125%'")
        after = page.evaluate("window.LogicGatesPage.view()")
        assert after["level"]["id"] == before["level"]["id"] and after["board"] == before["board"]
        assert after["stats"]["flips"] == flips


def test_the_result_sheet_marks_the_wrong_row_and_sets_the_switches(base):
    with phone(base) as page:
        assert "wrong" in page.inner_text("#lg-sheet-btn")
        page.click("#lg-sheet-btn")
        assert page.is_visible("#lg-sheet") and page.locator("#lg-sheet-table tr.lg-first-wrong").count() == 1
        sheet, board = page.locator("#lg-sheet").bounding_box(), page.locator("#board-scroll").bounding_box()
        assert board["y"] < sheet["y"], "the board stays in sight above the sheet"
        page.locator("#lg-sheet-table tr.pickable").nth(1).click()
        assert page.evaluate("window.LogicGatesPage.view().probe.inputs.A") == 1
        assert no_sideways_scroll(page)
        page.keyboard.press("Escape")
        assert page.is_hidden("#lg-sheet")
        page.evaluate("() => { const p = window.LogicGatesPage; p.send({action: 'pick', pin: 's:in:A'}); p.send({action: 'pick', pin: 'd:out:Y'}); }")
        assert page.inner_text("#lg-sheet-btn") == "Result: all right"


def test_sideways_is_a_bench_board_left_table_right(base):
    with phone(base, 740, 360) as page:
        board, table = page.locator("#board-panel").bounding_box(), page.locator("#check-panel").bounding_box()
        assert abs(board["y"] - table["y"]) < 4 and board["x"] + board["width"] <= table["x"]
        assert page.locator("#parts-panel").bounding_box()["y"] > board["y"]
        assert no_sideways_scroll(page)
        page.set_viewport_size({"width": 320, "height": 640})
        assert page.locator("#check-panel").bounding_box()["y"] > page.locator("#parts-panel").bounding_box()["y"]
        assert no_sideways_scroll(page)
