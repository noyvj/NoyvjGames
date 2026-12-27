"""The Desktop page (pc.html) in a real browser: zoom, pan and the minimap (R4-LGPC-2) and the other mouse and key extras."""

import contextlib

from browser_helpers import READY

# Put a row of NOT chips on the sandbox board, each fed by the one before: a wide circuit like the big computer levels.
CHAIN = """(n) => { const p = window.LogicGatesPage;
  p.send({action: 'start', level: 'sandbox'});
  for (let i = 1; i <= n; i++) { p.send({action: 'add', type: 'not'});
    p.send({action: 'wire', dest: i + '.A', src: i === 1 ? 'in:A' : (i - 1) + '.Y'}); } }"""

UNLOCK = """() => { const p = window.LogicGatesPage;
  p.send({action: 'wire', dest: 'out:Y', src: 'in:A'}); p.send({action: 'next'}); }"""


@contextlib.contextmanager
def desk(base, width=1280, height=800):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": width, "height": height}, service_workers="block", accept_downloads=True)
        ctx.route("**/*fastapicloud*/**", lambda route: route.abort())
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(base + "pc.html#play")
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#lg-board")
        page.evaluate("() => window.GameTutorial && document.querySelectorAll('[class*=tutorial]').forEach(n => n.remove())")
        yield page
        assert not errors, errors
        browser.close()


def view(page):
    return page.evaluate("window.LogicGatesPage.view()")


def unlock_not(page):
    page.evaluate(UNLOCK)
    assert "not" in [c["type"] for c in view(page)["shelf"] if c["unlocked"]]


def centre(page, selector):
    box = page.locator(selector).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def empty_spot(page):
    """A point on the board box with no chip, pin, switch or minimap under it."""
    box = page.locator("#board-scroll").bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] - 40


def scroll_left(page):
    return page.evaluate("document.getElementById('board-scroll').scrollLeft")


def test_wheel_zoom_keys_drag_pan_and_minimap(base):
    with desk(base) as page:
        unlock_not(page)
        page.evaluate(CHAIN, 8)
        assert page.inner_text("#lg-desk-zoom") == "100%"
        x, y = empty_spot(page)
        page.mouse.move(x, y)
        page.mouse.wheel(0, -100)
        page.wait_for_function("document.getElementById('lg-desk-zoom').textContent === '125%'")
        page.mouse.wheel(0, -100)
        page.wait_for_function("document.getElementById('lg-desk-zoom').textContent === '156%'")
        assert page.is_visible("#lg-minimap")
        before = scroll_left(page)
        wires = view(page)["board"]["wires"]
        page.mouse.down()
        page.mouse.move(x - 120, y, steps=4)
        page.mouse.up()
        assert scroll_left(page) > before, "dragging empty space pans"
        assert view(page)["board"]["wires"] == wires
        at = scroll_left(page)
        box = page.locator("#lg-minimap").bounding_box()
        page.mouse.click(box["x"] + box["width"] - 8, box["y"] + box["height"] / 2)
        assert scroll_left(page) > at, "a press on the right of the minimap goes right"
        page.keyboard.press("0")
        assert page.evaluate("document.getElementById('board-scroll').scrollWidth <= document.getElementById('board-scroll').clientWidth + 1")
        assert page.is_hidden("#lg-minimap")
        page.keyboard.press("+")
        fitted = page.inner_text("#lg-desk-zoom")
        page.click("#lg-desk-zoom-out")
        assert page.inner_text("#lg-desk-zoom") != fitted
        assert page.locator("#lg-board").count() == 1, "the minimap copy has no duplicate id"


def test_drag_a_wire_snaps_to_the_nearest_pin_both_ways_and_tapping_still_works(base):
    with desk(base) as page:
        ax, ay = centre(page, "[data-pin='s:in:A']")
        yx, yy = centre(page, "[data-pin='d:out:Y']")
        page.mouse.move(ax, ay)
        page.mouse.down()
        page.mouse.move(yx - 60, yy + 40, steps=4)
        assert page.is_visible(".lg-drag-line") and page.is_hidden(".lg-drag-ring")
        page.mouse.up()
        assert view(page)["board"]["wires"] == 0 and view(page)["armed"] is None, "letting go in empty space does nothing"
        page.mouse.move(ax, ay)
        page.mouse.down()
        page.mouse.move(yx - 25, yy + 10, steps=4)
        assert page.is_visible(".lg-drag-ring"), "near a pin it snaps"
        page.mouse.up()
        assert view(page)["board"]["lamps"][0]["src"] == "in:A" and view(page)["armed"] is None
        page.evaluate("window.LogicGatesPage.send({action: 'wire', dest: 'out:Y', src: ''})")
        ax, ay = centre(page, "[data-pin='s:in:A']")
        yx, yy = centre(page, "[data-pin='d:out:Y']")
        page.mouse.move(yx, yy)
        page.mouse.down()
        page.mouse.move(ax, ay, steps=4)
        page.mouse.up()
        assert view(page)["board"]["lamps"][0]["src"] == "in:A", "dragging from the input end works too"
        page.evaluate("window.LogicGatesPage.send({action: 'wire', dest: 'out:Y', src: ''})")
        page.click("[data-pin='s:in:A']")
        assert view(page)["armed"] == "in:A"
        page.click("[data-pin='d:out:Y']")
        assert view(page)["board"]["lamps"][0]["src"] == "in:A"


def chip_xy(page, chip):
    r = page.locator("#lg-board [data-chip='%d'] rect" % chip)
    return [float(r.get_attribute("x")), float(r.get_attribute("y"))]


def body(page, chip):
    """A point on a chip's title strip, clear of its pins."""
    box = page.locator("#lg-board [data-chip='%d'] rect" % chip).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + 8


def picked(page):
    return page.evaluate("window.LogicGatesSelect.picked()")


def test_box_select_move_together_copy_paste_and_delete(base):
    with desk(base) as page:
        unlock_not(page)
        page.evaluate(CHAIN, 2)
        page.mouse.click(*body(page, 1))
        assert picked(page) == [1]
        page.keyboard.down("Shift")
        box = page.locator("#board-scroll").bounding_box()
        page.mouse.move(box["x"] + 110, box["y"] + 4)
        page.mouse.down()
        page.mouse.move(box["x"] + box["width"] - 130, box["y"] + 150, steps=5)
        assert page.is_visible(".lg-select-box")
        page.mouse.up()
        page.keyboard.up("Shift")
        assert picked(page) == [1, 2], "a Shift+drag box picks both"
        first, second = chip_xy(page, 1), chip_xy(page, 2)
        x, y = body(page, 1)
        page.mouse.move(x, y)
        page.mouse.down()
        page.mouse.move(x + 20, y + 100, steps=5)
        page.mouse.up()
        moved = chip_xy(page, 1)
        assert moved[1] > first[1] + 60 and chip_xy(page, 2)[1] - second[1] == moved[1] - first[1], "they move together"
        page.keyboard.press("ArrowDown")
        assert chip_xy(page, 1)[1] == moved[1] + 20
        page.keyboard.press("Control+c")
        page.mouse.move(*empty_spot(page))
        page.keyboard.press("Control+v")
        v = view(page)
        assert len(v["board"]["chips"]) == 4 and picked(page) == [3, 4]
        assert v["board"]["chips"][3]["ins"][0]["src"] == "3.Y", "the wire between the copies came too"
        page.keyboard.press("Delete")
        assert len(view(page)["board"]["chips"]) == 2 and picked(page) == []
        page.keyboard.press("Control+a")
        assert picked(page) == [1, 2]
        page.keyboard.press("Escape")
        assert picked(page) == []
        kept = chip_xy(page, 1)
        page.reload()
        page.wait_for_selector("#lg-board [data-chip='1']")
        page.wait_for_function("+document.querySelector(\"#lg-board [data-chip='1'] rect\").getAttribute('y') === %d" % kept[1])


# Load a save with every level solved (so every chip is on the shelf) and open the empty sandbox.
SOLVE_ALL = """() => { const p = window.LogicGatesPage, levels = {};
  p.view().picker.forEach(ch => ch.levels.forEach(lv => { levels[lv.id] = { solved: true }; }));
  window.pyodide.globals.get('load_state')(window.pyodide.toPy({ schema: 1, meta: { levels: levels, current: 'sandbox' } })); }"""


def test_right_click_menu_opens_inside_duplicates_and_deletes(base):
    with desk(base) as page:
        page.evaluate(SOLVE_ALL)
        page.evaluate("() => { const p = window.LogicGatesPage; p.send({action: 'add', type: 'half_add'}); p.send({action: 'add', type: 'and'}); }")
        page.mouse.click(*body(page, 1), button="right")
        assert page.is_visible("#lg-chip-menu")
        page.click("#lg-chip-menu button:has-text('Open inside')")
        assert page.is_visible("#inside-panel") and "HALF ADDER" in page.inner_text("#inside-note")
        assert page.locator("#inside-board svg").count() == 1 and page.locator("#lg-board").count() == 1
        assert page.locator("#inside-board [data-pin]").count() == 0
        page.keyboard.press("Escape")
        assert page.is_hidden("#inside-panel")
        page.mouse.click(*body(page, 2), button="right")
        assert page.get_attribute("#lg-chip-menu button:has-text('Open inside')", "aria-disabled") == "true"
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        assert [c["type"] for c in view(page)["board"]["chips"]] == ["half_add", "and", "and"], "Duplicate"
        page.click("#chip-menu-3")
        page.click("#lg-chip-menu button:has-text('Delete')")
        assert len(view(page)["board"]["chips"]) == 2
        page.mouse.click(*body(page, 1))
        page.keyboard.press("m")
        assert page.is_visible("#lg-chip-menu")
        page.keyboard.press("Escape")
        assert page.locator("#lg-chip-menu").count() == 0


def test_gate_keys_put_the_chip_under_the_mouse(base):
    with desk(base) as page:
        page.evaluate(SOLVE_ALL)
        # The shared "Next up" chip joins the bar above the board a few seconds after load and moves the board down.
        page.wait_for_selector("#next-up-chip", state="visible", timeout=30000)
        box = page.locator("#lg-board").bounding_box()
        x, y = box["x"] + 300, box["y"] + 90
        page.mouse.move(x, y)
        for key, kind in (("a", "and"), ("o", "or"), ("n", "not"), ("x", "xor")):
            page.keyboard.press(key)
            chips = view(page)["board"]["chips"]
            assert chips[-1]["type"] == kind, key
        r = page.locator("#lg-board [data-chip='4'] rect").bounding_box()
        assert abs(r["x"] + 50 - x) < 25 and abs(r["y"] + 12 - y) < 25, "it lands under the mouse"
        page.keyboard.press("u")
        page.keyboard.press("u")
        count = len(view(page)["board"]["chips"])
        assert count < 4
        page.mouse.move(5, 5)
        page.keyboard.press("Shift+N")
        assert view(page)["board"]["chips"][-1]["type"] == "not"
        now = view(page)["level"]["id"]
        page.keyboard.press("n")                      # off the board N means "next level"; everything is solved, so nothing happens
        assert view(page)["level"]["id"] == now and len(view(page)["board"]["chips"]) == count + 1


SETTINGS_ICON = ".pc-icon-button[aria-label='Settings']"


def test_settings_controls_tab_rebinds_keys_and_keeps_them(base):
    with desk(base) as page:
        page.evaluate(SOLVE_ALL)
        page.click(SETTINGS_ICON)
        page.click("#settings-tab-controls")
        assert page.is_visible("#lg-keys-list") and page.is_hidden("#text-size-label")
        assert page.locator("#lg-keys-list li").count() >= 18
        page.click("#lg-key-gate-and")
        page.keyboard.press("q")
        assert "now Q" in page.inner_text("#lg-keys-status")
        page.click("#lg-key-gate-or")
        page.keyboard.press("q")                       # taking Q from AND says so
        assert "Add an AND gate no longer uses it" in page.inner_text("#lg-keys-status")
        page.click("#lg-key-gate-and")
        page.keyboard.press("w")
        page.click("#lg-key-undo")
        page.keyboard.press("k")
        assert "K" in page.inner_text("#pc-hintbar")
        page.click("#lg-key-zoom-in")
        page.keyboard.press("Escape")
        assert "Kept" in page.inner_text("#lg-keys-status") and page.is_visible("#settings-panel")
        page.keyboard.press("Escape")
        assert page.is_hidden("#settings-panel")
        page.evaluate("document.activeElement.blur()")
        page.keyboard.press("a")
        assert view(page)["board"]["count"] == 0, "the old key is free"
        page.keyboard.press("w")
        page.keyboard.press("q")
        assert [c["type"] for c in view(page)["board"]["chips"]] == ["and", "or"]
        page.keyboard.press("k")
        assert view(page)["board"]["count"] == 1
        page.reload()
        page.wait_for_selector("#lg-board")
        page.wait_for_function("window.LogicGatesKeys.actions.some(a => a.id === 'undo' && a.keys[0] === 'k')")
        page.click(SETTINGS_ICON)
        page.click("#settings-tab-controls")
        page.click("#lg-keys-reset")
        assert page.evaluate("localStorage.getItem('logic-gates:keys')") is None
        page.click("#settings-tab-display")
        assert page.is_visible("#text-size-label")


def test_the_classic_page_has_no_desktop_extras(base):
    from playwright.sync_api import sync_playwright
    from browser_helpers import open_game
    with sync_playwright() as p:
        browser, page = open_game(p, base)
        page.click("#settings-toggle-button")
        assert page.is_hidden("#settings-tabs") and page.is_hidden("#settings-controls") and page.is_visible("#text-size-label")
        assert page.locator("#lg-zoom-bar, #lg-minimap").count() == 0
        assert page.evaluate("window.LogicGatesKeys === undefined")
        assert not page.page_errors
        browser.close()


def test_timing_window_traces_a_sequence_level_and_steps_the_board(base):
    with desk(base) as page:
        page.evaluate(SOLVE_ALL)
        assert page.is_hidden("#timing-toggle-button"), "only sequence levels have steps"
        page.evaluate("window.LogicGatesPage.send({action: 'start', level: 'latch-up'})")
        page.click("#timing-toggle-button")
        page.wait_for_selector("#timing-table table")
        assert page.locator("#timing-table tr.lg-trace").count() == 4, "two switches and two lamps"
        page.click("#timing-step-1")
        assert view(page)["probe"]["step"] == 1
        assert page.locator("#timing-table td.now").count() == 4
        assert page.locator("#timing-table td.hi.edge").count() >= 1
        page.click("#timing-step-2")
        page.keyboard.press("t")
        assert page.is_hidden("#timing-panel") and view(page)["timing"] is None
        page.keyboard.press("t")
        assert page.is_visible("#timing-panel")
        page.keyboard.press("Escape")
        assert page.is_hidden("#timing-panel")


DROP = """(text) => { const dt = new DataTransfer(); dt.items.add(new File([text], 'mine.txt', { type: 'text/plain' }));
  for (const type of ['dragover', 'drop']) document.body.dispatchEvent(new DragEvent(type, { bubbles: true, cancelable: true, dataTransfer: dt })); }"""


def test_drop_or_choose_a_circuit_file_and_save_one(base, tmp_path):
    with desk(base) as page:
        page.evaluate(SOLVE_ALL)
        page.evaluate(DROP, "p = and(A, B)\nX := p\n")
        assert [c["type"] for c in view(page)["board"]["chips"]] == ["and"], "an empty sandbox is not asked about"
        page.evaluate(DROP, "p = or(A, B)\nX := p\n")
        assert page.is_visible("text=What is there now")
        page.click("button:has-text('Load it')")
        assert [c["type"] for c in view(page)["board"]["chips"]] == ["or"]
        page.click(".pc-dropdown-toggle, #pc-menu-button")
        page.click("#sandbox-toggle-button")
        with page.expect_download() as info:
            page.click("#sandbox-file-save")
        path = tmp_path / info.value.suggested_filename
        info.value.save_as(path)
        text = path.read_text()
        assert path.name == "circuit-sandbox.txt" and "c1 = or(A, B)" in text and "X := c1" in text
        page.set_input_files("#sandbox-file-input", files=[{"name": "c.txt", "mimeType": "text/plain", "buffer": b"q = xor(A, C)\nY := q\n"}])
        page.click("button:has-text('Load it')")
        assert [c["type"] for c in view(page)["board"]["chips"]] == ["xor"]
