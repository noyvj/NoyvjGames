"""The Desktop page's editor tools (R4-RSPC-1 onward), driven in a real browser."""
import pytest
from browser_helpers import READY, open_game  # noqa: F401  (the `base` fixture comes from conftest.py)

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import sync_playwright  # noqa: E402


def open_pc(p, base, width=1280, height=1100):
    browser, page = open_game(p, base, width, height)
    page.goto(base + "pc.html#play")
    page.wait_for_function(READY, timeout=90000)
    page.wait_for_selector("#room-holder svg", state="attached")
    page.evaluate("document.querySelectorAll('#difficulty-panel details, #difficulty-slot details').forEach(d => d.open = false)")
    return browser, page


def engine(page, **request):
    return page.evaluate("""r => { const d = {request: r, edit: true};
        document.dispatchEvent(new CustomEvent('robotScriptSend', {detail: d})); return d.result; }""", request)


def room_with_repeat(page):
    """The first room (in play order) whose toolbox has turns and repeats."""
    view = engine(page, action="open")
    for chapter in view["rooms"]:
        for room in chapter["rooms"]:
            v = engine(page, action="pick", room=room["id"])
            if {"F", "L", "R", "rep"} <= {x["k"] for x in v["program"]["palette"]}:
                return v
    raise AssertionError("no room with repeat")


def drag(page, source, target):
    page.locator(source).first.scroll_into_view_if_needed()
    a, b = page.locator(source).first.bounding_box(), page.locator(target).first.bounding_box()
    page.mouse.move(a["x"] + min(30, a["width"] / 2), a["y"] + a["height"] / 2)
    page.mouse.down()
    page.mouse.move(b["x"] + 40, b["y"] + b["height"] / 2, steps=8)
    page.mouse.up()


def text_of(page):
    return page.evaluate("""() => { const d = {request: {action: 'open'}};
        document.dispatchEvent(new CustomEvent('robotScriptSend', {detail: d})); return d.result.program.text; }""")


def test_blocks_drag_from_the_palette_reorder_and_drop_into_a_repeat(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        room_with_repeat(page)
        drag(page, "[data-testid=robot-script-add-rep]", "#program .gap")
        drag(page, "[data-testid=robot-script-add-F]", "#program .block .plist .gap")          # into the repeat
        drag(page, "[data-testid=robot-script-add-L]", "#program > .plist > li:last-child > .gap")
        assert text_of(page) == "main:\n  rep 3 {\n    F\n  }\n  L"
        drag(page, "#program > .plist > li > .node .node-label", "#program .block .plist li:last-child > .gap")   # move L inside
        assert text_of(page) == "main:\n  rep 3 {\n    F\n    L\n  }"
        # the click way back out: mark the first gap, then press the step's move button
        page.click("#program > .plist > li:first-child > .gap")
        page.click("#program .block .plist .node >> nth=1 >> .node-here")
        assert text_of(page) == "main:\n  L\n  rep 3 {\n    F\n  }"
        assert page.page_errors == []
        browser.close()


def test_f10_steps_the_debugger_and_a_step_shows_the_tiles_it_visited(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        engine(page, action="insert", kind="F")
        engine(page, action="insert", kind="F")
        assert "F10" in page.text_content("#debug-line")
        page.hover("#program .node[data-a='main/0'] .node-label")
        assert "No run yet" in page.text_content("#visit-card")
        page.mouse.move(5, 5)
        page.keyboard.press("F10")
        page.wait_for_function("document.querySelector('#debug-position').textContent.indexOf('column 2, row 2') === 0")
        assert "action 1 of 2" in page.text_content("#debug-line")
        assert page.locator("#program .node.running[data-a='main/0']").count() == 1
        assert page.text_content("#debug-holding") == "nothing"
        page.keyboard.press("F10")
        page.wait_for_function("document.querySelector('#debug-line').textContent.indexOf('action 2 of 2') > -1")
        page.hover("#program .node[data-a='main/1'] .node-label")
        assert "column 2, row 2; column 3, row 2" in page.text_content("#visit-card")
        assert page.locator(".rs-visited").count() == 2
        page.mouse.move(5, 5)
        assert page.locator("#visit-card").count() == 0
        page.focus("#program .node[data-a='main/0'] .node-x")          # the keyboard way to the card
        assert "Last run" in page.text_content("#visit-card")
        assert page.page_errors == []
        browser.close()


def test_the_text_view_types_a_program_and_ctrl_enter_runs_it(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        engine(page, action="insert", kind="F")
        page.click("#text-view-button")
        assert page.input_value("#text-program") == "main:\n  F"
        assert page.text_content("#text-gutter") == "1\n2"
        assert page.is_hidden("#program") and page.is_hidden("#palette")
        page.fill("#text-program", "f\njump")
        page.keyboard.press("Control+Enter")
        assert "Line 2" in page.text_content("#text-message")
        assert page.input_value("#text-program") == "f\njump"                  # nothing typed is lost
        page.fill("#text-program", "f\nf")
        page.keyboard.press("Control+Enter")
        page.wait_for_function("!document.querySelector('#result-card').hidden", timeout=30000)
        assert "Room cleared" in page.text_content("#result-title") or "Not finished" in page.text_content("#result-title") or "stopped" in page.text_content("#result-title")
        assert page.input_value("#text-program") == "main:\n  F\n  F"
        page.click("#text-view-button")
        assert page.locator("#program .node[data-a]").count() == 2
        assert page.page_errors == []
        browser.close()


def test_a_saved_routine_is_dragged_into_another_room(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        first = room_with_repeat(page)
        for kind in ("F", "L"):
            engine(page, action="insert", kind=kind)
        page.click("#snippets-drawer summary")
        page.fill("#snippet-name", "Corner")
        page.click("#snippet-save-button")
        assert "F L" in page.text_content("#snippet-list")
        later = [r["id"] for c in engine(page, action="open")["rooms"] for r in c["rooms"]]
        engine(page, action="pick", room=later[later.index(first["room"]["id"]) + 1])
        engine(page, action="clear")
        drag(page, "#snippet-list .snippet-chip", "#program .gap")
        assert text_of(page) == "main:\n  F\n  L"
        page.click("[aria-label='Insert Corner at the marked gap']")
        assert text_of(page) == "main:\n  F\n  L\n  F\n  L"
        engine(page, action="undo")
        assert text_of(page) == "main:\n  F\n  L"                       # one snippet is one edit
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        assert "Corner" in page.text_content("#snippet-list")
        assert page.page_errors == []
        browser.close()


def test_two_versions_are_compared_side_by_side_without_recording(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        engine(page, action="insert", kind="F")
        page.evaluate("document.getElementById('compare-toggle-button').click()")      # the Desktop shell shows it as an icon
        assert page.input_value("#compare-a") == "main:\n  F"
        page.fill("#compare-b", "F\nF")
        tally = page.text_content("#stat-runs")
        page.click("#compare-run-button")
        assert "differs" in page.text_content("#compare-summary")
        assert "only B" in page.text_content("#compare-diff") and "= same" in page.text_content("#compare-diff")
        assert page.locator("#compare-a-room .rs-path").count() == 1 and page.locator("#compare-b-room .rs-path").count() == 1
        assert page.text_content("#stat-runs") == tally
        page.fill("#compare-b", "jump")
        page.click("#compare-run-button")
        assert "cannot run" in page.text_content("#compare-b-result")
        assert page.page_errors == []
        browser.close()


def test_the_controls_tab_rebinds_the_keys(base):
    with sync_playwright() as p:
        browser, page = open_pc(p, base)
        page.evaluate("document.getElementById('settings-toggle-button').click()")
        page.click("#settings-tab-controls")
        assert page.is_hidden("#settings-display")
        page.click("#keys-list button[data-action=F]")
        page.keyboard.press("z")
        assert "already used" in page.text_content("#keys-message")
        page.keyboard.press("w")
        assert "Forward is now W" in page.text_content("#keys-message")
        page.click("#keys-list button[data-action=run]")
        page.keyboard.press("x")
        page.evaluate("document.getElementById('settings-toggle-button').click()")
        page.evaluate("document.activeElement.blur()")
        page.keyboard.press("f")
        page.keyboard.press("w")
        assert text_of(page) == "main:\n  F"                        # only the new key adds Forward
        assert page.text_content("#pc-hintbar span kbd") == "W L R"
        page.keyboard.press("x")
        page.wait_for_function("!document.querySelector('#result-card').hidden", timeout=30000)
        page.reload()
        page.wait_for_function(READY, timeout=90000)
        page.wait_for_selector("#room-holder svg", state="attached")
        page.keyboard.press("w")
        assert text_of(page).count("F") == 2
        assert page.page_errors == []
        browser.close()
